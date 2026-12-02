"""Backend ATS BF16/SDPA para preguntas B_adaptive bajo DQ56."""

from contextlib import ExitStack
import json
import platform
from time import perf_counter

from scripts.dq_gb10_verified_shards import verified_shards
from scripts.prepare_dq_pilot52_visual import file_digest, require
from scripts.run_gb10_ats_probe import QWEN_MEMORY_MAX, check_gb10
from research.dq_pilot_gb10_runtime_v1 import GENERATION, TransformersGB10Backend
from src.tfg_phase0.dialogue_vpr_phase_trace import DialoguePhaseTrace


PROFILE = "gb10_ats_sequential"
TIMEOUT_SECONDS = 300


def source_files(root):
    files = {
        "sequential_backend": root / "scripts/dq_gb10_sequential_backend.py",
        "ats_helpers": root / "scripts/dq_gb10_ats_q1.py",
        "ats_platform": root / "scripts/run_gb10_ats_probe.py",
        "ats_layout": root / "scripts/run_qwen3_gb10_load_worker.py",
        "ats_reader": root / "scripts/probe_qwen3_safetensors_dropbehind.py",
        "ats_shard_lease": root / "scripts/dq_gb10_verified_shards.py",
        "grouped_contract": root / "research/dq_pilot_e1_multivisual.py",
        "flexible_contract": root / "research/dq_pilot_flexible_v1.py",
        "flexible_projection": root / "research/dq_pilot_supervised_visual_v1.py",
        "iterative_context": root / "src/tfg_phase0/dq_iterative_context.py",
        "question_stop": root / "research/dq_pilot_question_stop.py",
        "termination_contract": root / "src/tfg_phase0/dq_flexible_abstention.py",
        "phase_trace": root / "src/tfg_phase0/dialogue_vpr_phase_trace.py",
    }
    if (repetition := root / "scripts/dq_exact_question_repetition.py").is_file():
        files["exact_question_repetition"] = repetition
    return files


def validate_request(request):
    require(request["session_id"].startswith("dq-dev-b-flexible-")
            and type(request["round_index"]) is int and request["round_index"] in (0, 1, 2)
            and request.get("visual_profile") == "B_adaptive"
            and ("iterative_context" in request) == (request["round_index"] > 0)
            and not request.get("automatic_abstention") and len(request["images"]) in (9, 10),
            "El perfil GB10 secuencial exige Flexible B_adaptive, historial por ronda, Top-10 y al menos nueve vistas")


class SequentialATSBackend(TransformersGB10Backend):
    ats_adaptive_cuda = True

    def __init__(self, *, model_root, runtime_manifest, trace_path, operation_sha256):
        super().__init__(model_root=model_root, runtime_manifest=runtime_manifest)
        self.phase = DialoguePhaseTrace(trace_path, operation_sha256)
        self.mappings = ExitStack()
        self.owners = []
        self.shards = {}

    def load(self):
        from scripts.dq_gb10_ats_q1 import load_mapper, materialize_rope, verified_payloads
        from scripts.run_qwen3_gb10_load_worker import checkpoint_layout
        import torch
        import transformers
        from transformers import AutoConfig, AutoProcessor, Qwen2_5_VLForConditionalGeneration

        started = perf_counter()
        spec = self.runtime_manifest
        require(platform.machine() == spec.architecture and torch.__version__ == spec.versions.torch
                and transformers.__version__ == spec.versions.transformers
                and torch.version.cuda == spec.versions.cuda_build, "Runtime DQ-Pilot divergente")
        manifest_path = self.model_root / "atlas-checkpoint-manifest.json"
        manifest_bytes = manifest_path.read_bytes()
        require(file_digest(manifest_bytes) == spec.checkpoint_manifest_sha256, "Checkpoint DQ-Pilot divergente")
        manifest = json.loads(manifest_bytes)
        torch.set_num_threads(8)
        torch.set_num_interop_threads(1)
        self.shards = self.mappings.enter_context(verified_shards(self.model_root, manifest, probe_only=True))
        verified_payloads(self.shards, manifest, self.phase.mark)
        layout = checkpoint_layout(self.model_root, self.shards)
        config = AutoConfig.from_pretrained(self.model_root, local_files_only=True)
        config._attn_implementation = "sdpa"
        config.dtype = torch.bfloat16
        self.processor = AutoProcessor.from_pretrained(self.model_root, local_files_only=True)
        with torch.device("meta"):
            self.model = Qwen2_5_VLForConditionalGeneration(config).eval()
        check_gb10(torch, self.phase.mark)
        self.torch = torch
        torch.cuda.reset_peak_memory_stats(0)
        load_mapper(torch, self.model, self.shards, layout, self.mappings, self.owners)
        materialize_rope(torch, self.model)
        require(self.processor.tokenizer.pad_token_id == GENERATION["pad_token_id"], "Tokenizer histórico divergente")
        load_ms = (perf_counter() - started) * 1000
        self.phase.mark("weights_mapped", tensors=len(self.owners), load_ms=load_ms,
                        **self.resource_snapshot())
        return {"cache_hit": False, "load_ms": load_ms, "profile": PROFILE, **self.resource_snapshot()}

    def generate(self, *, request, request_root):
        from scripts.dq_gb10_ats_q1 import encode_images_sequentially

        validate_request(request)
        core = self.model.model
        original = core.get_image_features
        handles = {}

        def features(pixel_values, image_grid_thw, **kwargs):
            cuda = self.torch.cuda
            cuda.synchronize(0)
            self.phase.mark("visual_encoder_started", images=len(image_grid_thw), **self.resource_snapshot())
            result = encode_images_sequentially(original, pixel_values, image_grid_thw, **kwargs)
            cuda.synchronize(0)
            self.phase.mark("visual_encoder_finished", **self.resource_snapshot())
            before = cuda.memory_reserved(0)
            cuda.empty_cache()
            self.phase.mark("vision_cache_released", reserved_before_bytes=before, **self.resource_snapshot())
            return result

        def begin():
            handles.update(self.phase.instrument(self.model, include_vision=False, cuda=self.torch.cuda))
            self.phase.mark("generation_started", **self.resource_snapshot())

        core.get_image_features = features
        self.on_model_generate = begin
        self.on_first_token = lambda: self.phase.mark("first_token", **self.resource_snapshot())
        try:
            result = super().generate(request=request, request_root=request_root)
            self.phase.mark("generation_finished", reason=result["termination_reason"],
                            generated_tokens=result["generated_tokens"], generation_ms=result["generation_ms"],
                            **self.resource_snapshot())
            return result
        finally:
            for handle in handles.values():
                handle.remove()
            del core.get_image_features
            self.on_model_generate = self.on_first_token = None

    def release(self, *, reason):
        released = super().release(reason=reason)
        # Keep alias owners and mappings alive until process exit if a reference survives.
        require(all(owner[-1] == [True] for owner in self.owners), "Referencias DQ activas al desmontar")
        try:
            for shard in self.shards.values():
                shard.check()
        finally:
            self.mappings.close()
        self.phase.mark("references_released", reason=reason, **released)
        return released
