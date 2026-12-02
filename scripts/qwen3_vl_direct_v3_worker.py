#!/usr/bin/env python3
"""Worker one-shot Direct V3; validate-only termina antes de Torch/GPU."""
from __future__ import annotations

import argparse
import hashlib
import json
import signal
import sys
import time
from contextlib import contextmanager
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from research.dialoguevpr_qwen3_vl_visual_questions_v1 import MODEL_SNAPSHOT_SHA256  # noqa: E402
from research.dialoguevpr_visual_direct_v3 import validate  # noqa: E402
from research.visual_question_telemetry_v1 import write_json_atomic  # noqa: E402
from src.tfg_phase0.xgrammar_guidance import build_transformers_logits_processor, build_xgrammar_profile, compile_json_schema, resolve_text_vocab_size  # noqa: E402


@contextmanager
def deadline(seconds: int):
    def handler(signum, frame):
        raise TimeoutError("generation_timeout")

    old = signal.signal(signal.SIGALRM, handler)
    signal.alarm(seconds)
    try:
        yield
    finally:
        signal.alarm(0)
        signal.signal(signal.SIGALRM, old)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def model_tree(root: Path) -> str:
    rows = [{"path": path.relative_to(root).as_posix(), "sha256": sha256(path)} for path in sorted(item for item in root.rglob("*") if item.is_file())]
    return hashlib.sha256(json.dumps(rows, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--campaign-root", type=Path, required=True)
    parser.add_argument("--authorization", type=Path, required=True)
    parser.add_argument("--model-root", type=Path, required=True)
    parser.add_argument("--output-root", type=Path, required=True)
    parser.add_argument("--validate-only", action="store_true")
    args = parser.parse_args()
    manifest = json.loads((args.campaign_root / "manifest.json").read_text(encoding="utf-8"))
    request = json.loads((args.campaign_root / "request.json").read_text(encoding="utf-8"))
    context = json.loads((args.campaign_root / "host-validation-context.json").read_text(encoding="utf-8"))
    authorization = json.loads(args.authorization.read_text(encoding="utf-8"))
    expected = manifest["budget"]
    if (
        manifest.get("status") != "DIRECT_V3_HIGHRES_PILOT_PREPARED_NOT_GPU_AUTHORIZED"
        or request.get("policy_id") != "dialoguevpr_visual_direct_v3"
        or request.get("configuration") != "ATLAS_4_HIGHRES"
        or len(request.get("images", ())) != 2
        or context.get("sent_to_visual_model") is not False
        or sha256(args.campaign_root / "request.json") != manifest.get("request_sha256")
        or sha256(args.campaign_root / "host-validation-context.json") != manifest.get("host_validation_context_sha256")
        or authorization.get("manifest_sha256") != sha256(args.campaign_root / "manifest.json")
        or authorization.get("request_sha256") != manifest.get("request_sha256")
        or authorization.get("worker_sha256") != sha256(Path(__file__))
        or expected != {"maximum_model_loads": 1, "maximum_multimodal_inferences": 1, "input_atlases": 2, "maximum_new_tokens": 512, "automatic_retries": 0, "fallbacks": 0, "batching": False}
    ):
        raise SystemExit("cadena Direct V3 incompatible")
    paths = []
    for row in request["images"]:
        path = (args.campaign_root / row["logical_path"]).resolve()
        if args.campaign_root.resolve() not in path.parents or not path.is_file() or path.is_symlink() or sha256(path) != row["sha256"]:
            raise SystemExit("atlas Direct V3 incompatible")
        paths.append(path)
    if args.validate_only:
        from transformers import AutoConfig, AutoTokenizer

        tokenizer = AutoTokenizer.from_pretrained(args.model_root, local_files_only=True)
        config = AutoConfig.from_pretrained(args.model_root, local_files_only=True)
        compile_json_schema(
            build_xgrammar_profile(tokenizer=tokenizer, vocab_size=resolve_text_vocab_size(config), stop_token_ids=(151643, 151645)),
            request["schema"],
        )
        print(json.dumps({"status": "VALIDATION_PASS_NO_GPU", "images": 2, "xgrammar": "compiled", "description_in_prompt": False, "effective_inferences": 0}, sort_keys=True))
        return 0
    if authorization.get("approved") is not True or authorization.get("gpu_authorized") is not True or authorization.get("authorization_consumed") is not False:
        raise SystemExit("GPU Direct V3 no autorizada")
    if args.output_root.exists() or model_tree(args.model_root) != MODEL_SNAPSHOT_SHA256:
        raise SystemExit("output/snapshot Direct V3 incompatible")

    args.output_root.mkdir(parents=True)
    import torch
    from PIL import Image
    from transformers import AutoConfig, AutoProcessor, Qwen3VLForConditionalGeneration

    model = processor = None
    try:
        started = time.perf_counter()
        processor = AutoProcessor.from_pretrained(args.model_root, local_files_only=True)
        config = AutoConfig.from_pretrained(args.model_root, local_files_only=True)
        model = Qwen3VLForConditionalGeneration.from_pretrained(args.model_root, local_files_only=True, dtype=torch.bfloat16, device_map="cuda", attn_implementation="sdpa")
        model.eval()
        torch.cuda.reset_peak_memory_stats()
        torch.cuda.synchronize()
        load_ms = (time.perf_counter() - started) * 1000
        content = []
        for path in paths:
            with Image.open(path) as image:
                content.append({"type": "image", "image": image.convert("RGB").copy()})
        content.append({"type": "text", "text": request["prompt"]})
        compiled = compile_json_schema(
            build_xgrammar_profile(tokenizer=processor.tokenizer, vocab_size=resolve_text_vocab_size(config), stop_token_ids=(151643, 151645)),
            request["schema"],
        )
        guided = build_transformers_logits_processor(compiled)
        inputs = processor.apply_chat_template([{"role": "user", "content": content}], tokenize=True, add_generation_prompt=True, return_dict=True, return_tensors="pt").to(model.device)
        started = time.perf_counter()
        with deadline(240), torch.inference_mode():
            output = model.generate(**inputs, max_new_tokens=512, do_sample=False, logits_processor=[guided])[:, inputs.input_ids.shape[1]:]
        torch.cuda.synchronize()
        latency_ms = (time.perf_counter() - started) * 1000
        raw = processor.batch_decode(output, skip_special_tokens=True, clean_up_tokenization_spaces=False)[0]
        write_json_atomic(args.output_root / "raw-output.json", {"schema_version": "1.0", "contract_version": "dq-dev672-direct-v3-raw-v1", "raw_output": raw, "raw_output_sha256": hashlib.sha256(raw.encode()).hexdigest(), "input_tokens": int(inputs.input_ids.shape[1]), "output_tokens": int(output.shape[1]), "maximum_new_tokens": 512, "image_count": 2, "automatic_retries": 0})
        write_json_atomic(args.output_root / "telemetry.json", {"schema_version": "1.0", "contract_version": "dq-dev672-direct-v3-telemetry-v1", "model_loads": 1, "inferences": 1, "image_count": 2, "model_load_ms": load_ms, "generation_latency_ms": latency_ms, "input_tokens": int(inputs.input_ids.shape[1]), "output_tokens": int(output.shape[1]), "peak_cuda_allocated_bytes": int(torch.cuda.max_memory_allocated()), "automatic_retries": 0, "fallbacks": 0, "batching": False})
        try:
            checked = validate(json.loads(raw), request=request, description_original=context["description_original"], history=context["history"])
            write_json_atomic(args.output_root / "decision.json", checked)
            write_json_atomic(args.output_root / "outcome.json", {"status": "ASK_PENDING_INDEPENDENT_REVIEW" if checked["action"] == "ASK" else checked["action"], "semantic_review_required": checked.get("semantic_review_required", False), "perceptual_review_required": checked.get("perceptual_review_required", False), "human_answer_authorized": False, "ct2l_e1_authorized": False})
        except Exception as error:
            reasons = list(getattr(error, "reasons", ())) or [f"{type(error).__name__}:{str(error)[:500]}"]
            write_json_atomic(args.output_root / "failure.json", {"status": "validation_rejected", "error_type": type(error).__name__, "reasons": reasons, "raw_preserved": True, "automatic_retries": 0})
            write_json_atomic(args.output_root / "outcome.json", {"status": "VALIDATION_REJECTED", "reasons": reasons, "human_answer_authorized": False, "ct2l_e1_authorized": False})
        return 0
    finally:
        if model is not None:
            del model, processor
            import gc

            gc.collect()
            torch.cuda.empty_cache()


if __name__ == "__main__":
    raise SystemExit(main())
