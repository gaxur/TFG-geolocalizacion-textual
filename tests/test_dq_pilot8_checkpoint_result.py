import json
from pathlib import Path

from safetensors import safe_open

ROOT = Path(__file__).resolve().parents[1]
MODEL = Path("/home/dataai/models/hf/DQ-Pilot-cf5c7b8a79ce")
RUN = json.loads(Path("/tmp/opencode/dq-pilot8-shard-download-result.json").read_text())
MANIFEST = json.loads((MODEL / "atlas-checkpoint-manifest.json").read_text())
AUTH = json.loads((ROOT / "config/dq_pilot8_shard_download_authorization.json").read_text())
CONSUMED = json.loads((ROOT / "config/dq_pilot8_shard_download_authorization.consumed.json").read_text())


def test_authorization_and_execution_are_exact_and_consumed():
    assert AUTH["model_id"] == MANIFEST["model_id"] == "graysonggg/dlgpr"
    assert AUTH["revision"] == MANIFEST["revision"] == "cf5c7b8a79ce055a83706fcbe0b94edf31b1cb40"
    assert AUTH["filenames"] == [row["filename"] for row in MANIFEST["shards"]]
    assert CONSUMED["authorization_consumed"] is True and CONSUMED["reusable"] is False
    assert CONSUMED["downloaded"] == CONSUMED["maximum_downloads"] == 4
    assert CONSUMED["additional_download_authorized"] is False


def test_all_shards_have_exact_sizes_and_manifest_hashes():
    for shard in MANIFEST["shards"]:
        path = MODEL / shard["filename"]
        assert path.is_file() and not path.is_symlink()
        assert path.stat().st_size == shard["size_bytes"]
        assert shard["header_valid"] is True
    assert sum(row["size_bytes"] for row in MANIFEST["shards"]) == MANIFEST["download_object_bytes"] == 16584414544


def test_safetensors_headers_match_index_without_loading_weights():
    index = json.loads((MODEL / "model.safetensors.index.json").read_text())
    by_shard = {}
    for tensor, shard in index["weight_map"].items():
        by_shard.setdefault(shard, set()).add(tensor)
    for shard in MANIFEST["shards"]:
        with safe_open(MODEL / shard["filename"], framework="pt", device="cpu") as stream:
            keys = set(stream.keys())
            metadata = stream.metadata()
        assert keys == by_shard[shard["filename"]]
        assert len(keys) == shard["tensor_count"]
        assert metadata == {"format": "pt"}
    assert len(index["weight_map"]) == MANIFEST["index"]["tensor_entries"] == 729


def test_download_was_sequential_without_xet_retries_or_duplicates():
    assert RUN["status"] == "SHARDS_DOWNLOADED_AND_VERIFIED"
    assert RUN["downloaded"] == 4 and RUN["maximum_concurrent_downloads"] == 1
    assert RUN["automatic_retries"] == 0 and RUN["xet_disabled"] is True
    assert all(row["automatic_retries"] == 0 and row["integrity_pass"] for row in RUN["telemetry"])
    assert all(row["maximum_incomplete_file_count"] <= 1 for row in RUN["telemetry"])
    assert all(row["temporary_files_after"] == [] for row in RUN["telemetry"])
    assert list((MODEL / ".cache/huggingface/download").glob("*.incomplete")) == []
    assert MANIFEST["download"]["global_cache_duplicates"] == 0


def test_final_reserve_and_no_gpu_or_inference():
    assert RUN["free_bytes_after"] >= RUN["final_reserve_bytes"]
    assert CONSUMED["reserve_margin_bytes"] == RUN["free_bytes_after"] - RUN["final_reserve_bytes"] == 179703808
    assert CONSUMED["gpu_used"] is False and CONSUMED["inferences"] == 0 and CONSUMED["training"] is False
    assert MANIFEST["verification"] == {"weights_loaded": False, "gpu_used": False, "inferences": 0, "training": False, "safetensors_headers_only": True}


def test_configuration_tokenizer_and_processor_assets_are_present():
    required = ["config.json", "generation_config.json", "tokenizer.json", "tokenizer_config.json", "preprocessor_config.json", "chat_template.jinja", "model.safetensors.index.json"]
    assert all((MODEL / name).is_file() for name in required)
    assert MANIFEST["configuration"]["architecture"] == "Qwen2_5_VLForConditionalGeneration"
    assert MANIFEST["configuration"]["dtype"] == "bfloat16"
