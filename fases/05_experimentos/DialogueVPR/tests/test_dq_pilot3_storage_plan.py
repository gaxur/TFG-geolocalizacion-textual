import json
import subprocess
import sys
from pathlib import Path

from importlib import import_module

download_dq_pilot_shards = import_module("fases.05_experimentos.DialogueVPR.scripts.download_dq_pilot_shards")
FINAL_RESERVE_BYTES = download_dq_pilot_shards.FINAL_RESERVE_BYTES
SHARDS = download_dq_pilot_shards.SHARDS
verify_shard = download_dq_pilot_shards.verify_shard

ROOT = Path(__file__).resolve().parents[4]
AUDIT = json.loads((ROOT / "fases/05_experimentos/DialogueVPR/config/dq_pilot3_storage_audit.json").read_text())
AUTH = json.loads((ROOT / "fases/05_experimentos/DialogueVPR/config/dq_pilot3_shard_download_authorization.template.json").read_text())


def test_storage_audit_rejects_all_current_destinations():
    assert AUDIT["status"] == "NO_SUITABLE_PERSISTENT_DESTINATION_AVAILABLE"
    root = AUDIT["persistent_filesystems"][0]
    assert root["target"] == "/" and root["persistent"] is True
    assert root["available_bytes"] < AUDIT["space_policy"]["minimum_available_before_download_bytes"]
    assert all(row["suitable"] is False for row in AUDIT["non_persistent_filesystems"])
    assert AUDIT["mount_discovery"]["nfs_or_shared_mounts"] == []
    assert AUDIT["mount_discovery"]["unmounted_data_disks"] == []


def test_real_hub_object_sizes_and_margin_are_used():
    object_bytes = sum(size for size, _ in SHARDS.values())
    checkpoint = AUDIT["checkpoint"]
    assert object_bytes == 16584414544
    assert checkpoint["download_object_bytes_from_hub"] == object_bytes
    assert checkpoint["tensor_payload_bytes_from_index"] == 16584333312
    assert checkpoint["safetensors_container_overhead_bytes"] == object_bytes - 16584333312
    assert AUDIT["space_policy"]["minimum_available_before_download_bytes"] == object_bytes + FINAL_RESERVE_BYTES


def test_exact_cache_reuse_was_not_found():
    reuse = AUDIT["cache_reuse"]
    assert reuse["exact_official_blobs_found"] == 0
    assert reuse["complete_shards_found"] == 0
    assert reuse["hardlink_reuse_available"] is False
    assert reuse["opaque_xet_chunks_treated_as_verified_shards"] is False


def test_download_authorization_is_pending_and_exact():
    assert AUTH["approved"] is False and AUTH["gpu_permitted"] is False
    assert AUTH["revision"] == "cf5c7b8a79ce055a83706fcbe0b94edf31b1cb40"
    assert AUTH["filenames"] == list(SHARDS)
    assert AUTH["maximum_downloads"] == 4 and AUTH["automatic_retries"] == 0
    assert AUTH["minimum_final_reserve_bytes"] == FINAL_RESERVE_BYTES


def test_insufficient_space_preflight_blocks_without_network(tmp_path, monkeypatch, capsys):
    # Reproducir la disponibilidad de la auditoría sin abrir el almacén real de modelos.
    free = AUDIT["persistent_filesystems"][0]["available_bytes"]
    monkeypatch.setattr(download_dq_pilot_shards, "available_bytes", lambda directory: free)
    monkeypatch.setattr(sys, "argv", ["preflight", "--destination", str(tmp_path), "--preflight-only"])
    assert download_dq_pilot_shards.main() == 2
    report = json.loads(capsys.readouterr().out)
    assert report["free_bytes"] == free
    assert report["status"] == "BLOCKED_INSUFFICIENT_SPACE"
    assert report["network_opened"] is False
    assert not any(report["verified_shards"].values())


def test_execute_cannot_start_without_approved_authorization(tmp_path):
    destination = tmp_path / "model"
    destination.mkdir()
    result = subprocess.run(
        [
            sys.executable,
            str(ROOT / "fases/05_experimentos/DialogueVPR/scripts/download_dq_pilot_shards.py"),
            "--destination",
            str(destination),
            "--authorization",
            str(ROOT / "fases/05_experimentos/DialogueVPR/config/dq_pilot3_shard_download_authorization.template.json"),
            "--execute",
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    assert result.returncode != 0
    assert "no se abrió red" in result.stderr
    assert list(destination.iterdir()) == []


def test_verify_shard_requires_exact_size_and_hash(tmp_path):
    path = tmp_path / "shard.safetensors"
    path.write_bytes(b"not-a-shard")
    assert verify_shard(path, len(b"not-a-shard"), "0" * 64) is False
