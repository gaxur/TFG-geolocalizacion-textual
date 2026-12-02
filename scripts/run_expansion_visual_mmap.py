#!/usr/bin/env python3
"""Genera F4 con la torre visual FP32 completa y una sola carga verificada."""

from argparse import Namespace
from hashlib import sha256
from pathlib import Path
import resource
import sys
from time import monotonic

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.run_expansion_stage_worker import OUT, REGIONS, identify_bundles, publish
from scripts.run_f4_crosstext2loc import command_embed
from scripts.validate_expansion_gallery import load_pinned_runtime


def main():
    stage, staging, raster, image, utils_sha, source, transfer = sys.argv[1:]
    if stage != "embed" or transfer not in {"visual_only", "full_transfer"}:
        raise ValueError("Este worker genera únicamente embeddings")
    runtime = load_pinned_runtime(source)
    checkpoint = ROOT / "checkpoints/CrossText2Loc" / runtime.EXPECTED_CHECKPOINT_NAME
    clip = Path("/models") / runtime.EXPECTED_CLIP_WEIGHTS_NAME
    cvg = ROOT / "external/CVG-Text"
    config = runtime.ModelConfig(checkpoint, clip, cvg, utils_sha, loader="direct_mmap",
                                device="cpu" if transfer == "visual_only" else "cuda")
    started = monotonic()
    spans = {}
    with (OUT / "visual-phases.tsv").open("x", encoding="utf-8", buffering=1) as trace:
        def phase(name):
            trace.write(f"{monotonic() - started:.6f}\t{name}\n")

        phase("verify_raster_lineage")
        f1 = Path(staging) / "f1"
        visuals = identify_bundles(Path(raster) / "raster", "catalog")
        components = runtime.load_model_components(config, phase=phase)
        if transfer == "visual_only":
            phase("transfer_visual_encoder_to_device")
            components[0].visual.to("cuda")
            if str(components[0].dtype) != "torch.float32":
                raise ValueError("La torre visual debe conservar FP32")
            phase("visual_encoder_ready")
        spans["load_seconds"] = monotonic() - started
        for region in REGIONS:
            phase("region_start_" + region)
            before = monotonic()
            catalog = f1 / f"{region}-f1-50m.json"
            command_embed(Namespace(visual_bundle=visuals[sha256(catalog.read_bytes()).hexdigest()],
                catalog_manifest=catalog, region_config=f1 / f"{region}-region.json",
                selection=f1 / f"{region}-f4-full-selection.json", checkpoint=checkpoint, clip_weights=clip,
                cvg_text_root=cvg, cvg_utils_sha256=utils_sha, container_image_id=image, device="cuda",
                output_root=OUT / "embeddings"), components=components)
            spans[region] = monotonic() - before
            phase("region_done_" + region)
        import torch
        gpu = {"peak_allocated_bytes": int(torch.cuda.max_memory_allocated()),
               "peak_reserved_bytes": int(torch.cuda.max_memory_reserved())}
        del components
        torch.cuda.empty_cache()
        phase("references_released")
    group = Path("/sys/fs/cgroup/memory.peak")
    publish("worker-resources.json", {"elapsed_seconds": monotonic() - started, "durations_seconds": spans,
            "cgroup_memory_peak_bytes": int(group.read_text()) if group.is_file() else None,
            "process_max_rss_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
            "cuda": gpu, "worker_source_sha256": sha256(Path(__file__).read_bytes()).hexdigest(),
            "model_loader": "direct_mmap", "transfer": transfer,
            "model_loader_sha256": sha256(Path(source).read_bytes()).hexdigest()})


if __name__ == "__main__":
    main()
