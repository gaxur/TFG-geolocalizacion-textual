import hashlib
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RUN = Path("/tmp/opencode/dq-pilot5-docker-removal-result.json")
FINAL = Path("/tmp/opencode/dq-pilot5-docker-removal-final-manifest.json")
AUTH = json.loads((ROOT / "config/dq_pilot5_docker_image_removal_authorization.json").read_text())
CONSUMED = json.loads((ROOT / "config/dq_pilot5_docker_image_removal_authorization.consumed.json").read_text())
AUDIT = json.loads((ROOT / "config/dq_pilot4_docker_recovery_audit.json").read_text())


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_authorization_and_result_chain():
    result = json.loads(RUN.read_text())
    final = json.loads(FINAL.read_text())
    assert sha256(ROOT / "config/dq_pilot5_docker_image_removal_authorization.json") == CONSUMED["authorization_sha256_before_execution"]
    assert sha256(RUN) == CONSUMED["result_sha256"] == final["raw_result_sha256"]
    assert result["status"] == final["status"] == "AUTHORIZED_LIST_EXHAUSTED_TARGET_NOT_REACHED"
    assert len(result["removed"]) == len(AUTH["allowed_image_ids"]) == 21


def test_every_authorized_image_was_removed_successfully():
    result = json.loads(RUN.read_text())
    assert [row["image_id"] for row in result["removed"]] == AUTH["allowed_image_ids"]
    assert all(row["docker_returncode"] == 0 for row in result["removed"])
    assert all(row["docker_stdout"] == [f"Deleted: {row['image_id']}"] for row in result["removed"])
    assert all(row["docker_stderr"] == [] for row in result["removed"])
    for image_id in AUTH["allowed_image_ids"]:
        assert subprocess.run(["docker", "image", "inspect", image_id], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode != 0


def test_space_recovery_and_gate_failure_are_exact():
    result = json.loads(RUN.read_text())
    assert result["free_bytes_before"] == 6518169600
    assert result["free_bytes_after"] == 6518595584
    assert result["free_bytes_after"] - result["free_bytes_before"] == 425984
    assert sum(row["physical_bytes_recovered"] for row in result["removed"]) == 425984
    assert result["free_bytes_after"] < result["target_available_bytes"] == 21953123664
    assert result["target_available_bytes"] - result["free_bytes_after"] == 15434528080


def test_reserve_and_protected_images_remain_present():
    for image_id in AUDIT["phase_1_reserve_candidate_ids"] + AUDIT["classification"]["A_PROTECTED"]["notable_images"]:
        assert subprocess.run(["docker", "image", "inspect", image_id], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0


def test_containers_volumes_and_snapshot_are_unchanged():
    final = json.loads(FINAL.read_text())
    assert len(subprocess.check_output(["docker", "ps", "-a", "-q"], text=True).splitlines()) == 26
    assert len(subprocess.check_output(["docker", "volume", "ls", "-q"], text=True).splitlines()) == 13
    protected = final["protected_resources_after"]
    assert protected["containers"] == 26 and protected["volumes"] == 13
    assert protected["snapshot_sha256"] == AUTH["protected_snapshot_sha256"]


def test_consumption_is_terminal_and_no_other_actions_occurred():
    assert CONSUMED["authorization_consumed"] is True and CONSUMED["reusable"] is False
    assert CONSUMED["additional_removal_authorized"] is False
    assert CONSUMED["build_cache_modified"] is False
    final = json.loads(FINAL.read_text())
    assert final["docker_results"]["force_used"] is False
    assert final["docker_results"]["global_prune_used"] is False
    assert final["weights_downloaded"] is False and final["gpu_used"] is False and final["inferences"] == 0
