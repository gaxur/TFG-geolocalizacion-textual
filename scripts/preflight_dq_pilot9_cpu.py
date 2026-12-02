#!/usr/bin/env python3
"""Preflight CPU/meta de DQ-Pilot; no carga pesos ni permite CUDA."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import sys
import time
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--runtime", type=Path, required=True)
    parser.add_argument("--model-root", type=Path, required=True)
    parser.add_argument("--request-root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise SystemExit("output preflight CPU preexistente")
    if os.environ.get("CUDA_VISIBLE_DEVICES") != "":
        raise SystemExit("CUDA_VISIBLE_DEVICES debe ser cadena vacía")
    runtime = json.loads(args.runtime.read_text(encoding="utf-8"))
    request = json.loads((args.request_root / "request.json").read_text(encoding="utf-8"))
    checkpoint = json.loads((args.model_root / "atlas-checkpoint-manifest.json").read_text(encoding="utf-8"))
    if runtime.get("status") != "CPU_RUNTIME_PREPARED_GPU_NOT_AUTHORIZED":
        raise SystemExit("runtime DQ-Pilot incompatible")
    if checkpoint.get("status") != "CHECKPOINT_WEIGHTS_COMPLETE_SHA256_VERIFIED_SAFETENSORS_VALID":
        raise SystemExit("checkpoint DQ-Pilot incompatible")
    if request.get("query_id") != "H27" or request["constraints"].get("ground_truth_used") is not False:
        raise SystemExit("request H27 incompatible")

    import accelerate
    import numpy
    import psutil
    import safetensors
    import tokenizers
    import torch
    import transformers
    from accelerate import init_empty_weights
    from transformers import AutoConfig, AutoProcessor, AutoTokenizer, Qwen2_5_VLForConditionalGeneration

    if torch.cuda.is_available():
        raise SystemExit("CUDA debe permanecer invisible en preflight CPU")
    process = psutil.Process()
    rss_before = process.memory_info().rss
    config = AutoConfig.from_pretrained(args.model_root, local_files_only=True)
    tokenizer = AutoTokenizer.from_pretrained(args.model_root, local_files_only=True)
    processor = AutoProcessor.from_pretrained(args.model_root, local_files_only=True)
    source_template = (args.model_root / "chat_template.jinja").read_text(encoding="utf-8")
    if tokenizer.chat_template != source_template:
        raise SystemExit("chat template tokenizer/fichero divergente")

    images = {}
    for row in request["images"]:
        path = args.request_root / "blind" / row["logical_path"]
        if sha256(path) != row["sha256"]:
            raise SystemExit("imagen H27 divergente")
        with Image.open(path) as image:
            images[row["image_ref"]] = image.convert("RGB").copy()
    messages = []
    image_order = []
    for message in request["native_messages"]:
        if isinstance(message["content"], str):
            messages.append(message)
            continue
        content = []
        for item in message["content"]:
            if item["type"] == "image":
                image_order.append(item["image_ref"])
                content.append({"type": "image", "image": images[item["image_ref"]]})
            else:
                content.append(item)
        messages.append({"role": message["role"], "content": content})
    started = time.perf_counter()
    encoded = processor.apply_chat_template(messages, tokenize=True, add_generation_prompt=True, return_dict=True, return_tensors="pt")
    processor_ms = (time.perf_counter() - started) * 1000
    rendered = processor.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
    for image in images.values():
        image.close()

    rss_before_meta = process.memory_info().rss
    started = time.perf_counter()
    with init_empty_weights(include_buffers=True):
        model = Qwen2_5_VLForConditionalGeneration(config)
    meta_init_ms = (time.perf_counter() - started) * 1000
    parameter_count = sum(parameter.numel() for parameter in model.parameters())
    buffer_count = sum(buffer.numel() for buffer in model.buffers())
    parameter_devices = sorted({str(parameter.device) for parameter in model.parameters()})
    buffer_devices = sorted({str(buffer.device) for buffer in model.buffers()})
    rss_after_meta = process.memory_info().rss
    del model

    document = {
        "schema_version": "1.0",
        "contract_version": "dq-pilot9-cpu-preflight-v1",
        "status": "DQ_PILOT_ARM64_CPU_PREFLIGHT_PASS",
        "runtime_sha256": sha256(args.runtime),
        "checkpoint_manifest_sha256": sha256(args.model_root / "atlas-checkpoint-manifest.json"),
        "request_sha256": sha256(args.request_root / "request.json"),
        "platform": {"machine": platform.machine(), "python": platform.python_version(), "executable": sys.executable},
        "versions": {"torch": torch.__version__, "transformers": transformers.__version__, "tokenizers": tokenizers.__version__, "safetensors": safetensors.__version__, "numpy": numpy.__version__, "accelerate": accelerate.__version__},
        "imports": {"Qwen2_5_VLConfig": type(config).__name__, "Qwen2_5_VLForConditionalGeneration": Qwen2_5_VLForConditionalGeneration.__name__, "processor": type(processor).__name__, "image_processor": type(processor.image_processor).__name__, "tokenizer": type(tokenizer).__name__},
        "compatibility": {"bf16_config": str(config.dtype) == "torch.bfloat16", "sdpa_class_supported": getattr(Qwen2_5_VLForConditionalGeneration, "_supports_sdpa", False) is True, "flash_attention_used": False, "weights_loaded": False, "cuda_visible": False},
        "chat_template": {"file_sha256": sha256(args.model_root / "chat_template.jinja"), "tokenizer_matches_file": True, "rendered_sha256": hashlib.sha256(rendered.encode()).hexdigest(), "rendered_characters": len(rendered)},
        "h27": {"image_order": image_order, "input_tokens": int(encoded.input_ids.shape[1]), "pixel_values_shape": list(encoded.pixel_values.shape), "image_grid_thw": encoded.image_grid_thw.tolist(), "processor_ms": processor_ms},
        "meta_model": {"parameter_count": parameter_count, "buffer_count": buffer_count, "parameter_devices": parameter_devices, "buffer_devices": buffer_devices, "init_ms": meta_init_ms, "rss_before_bytes": rss_before_meta, "rss_after_bytes": rss_after_meta, "rss_delta_bytes": rss_after_meta - rss_before_meta},
        "process": {"rss_initial_bytes": rss_before, "rss_final_bytes": process.memory_info().rss},
        "execution": {"gpu_used": False, "weights_loaded": False, "generate_called": False, "inferences": 0, "network_used": False, "downloads": 0},
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(document, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": document["status"], "input_tokens": document["h27"]["input_tokens"], "parameter_count": parameter_count, "output_sha256": sha256(args.output)}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
