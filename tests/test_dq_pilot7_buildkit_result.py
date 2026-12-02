import hashlib
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AUDIT = json.loads(Path("/tmp/opencode/dq-pilot6-buildkit-audit-v1/audit.json").read_text())
RUN = Path("/tmp/opencode/dq-pilot7-buildkit-prune-result.json")
RESULT = json.loads(RUN.read_text())
FINAL = json.loads(Path("/tmp/opencode/dq-pilot7-buildkit-prune-final-manifest.json").read_text())
AUTH_PATH = ROOT / "config/dq_pilot7_buildkit_prune_authorization.json"
CONSUMED = json.loads((ROOT / "config/dq_pilot7_buildkit_prune_authorization.consumed.json").read_text())


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_authorization_result_and_manifest_chain():
    assert sha256(AUTH_PATH) == CONSUMED["authorization_sha256_before_execution"] == FINAL["authorization_sha256"]
    assert sha256(RUN) == CONSUMED["raw_result_sha256"] == FINAL["raw_result_sha256"]
    assert RESULT["status"] == FINAL["status"] == "TARGET_REACHED"
    assert CONSUMED["authorization_consumed"] is True and CONSUMED["reusable"] is False


def test_only_audit_records_were_pruned_and_gate_stopped_early():
    audit_ids = {row["record_id"] for row in AUDIT["candidate_records"]}
    removed = [row["record_id"] for row in RESULT["removed"]]
    assert len(removed) == len(set(removed)) == 171
    assert set(removed) <= audit_ids
    assert len(audit_ids - set(removed)) == 18
    assert FINAL["records"]["outside_audit_pruned"] == 0
    assert FINAL["records"]["conserved_after_gate"] == 18


def test_every_operation_succeeded_and_pruned_record_is_absent():
    assert all(row["returncode"] == 0 for row in RESULT["removed"])
    assert all(row["stderr"] == [] for row in RESULT["removed"])
    assert all(row["stdout"] for row in RESULT["removed"])
    assert all(row["record_still_present"] is False for row in RESULT["removed"])


def test_space_gate_and_authoritative_recovery():
    assert RESULT["free_bytes_before"] == 6488915968
    assert RESULT["free_bytes_after"] == 22135431168
    assert RESULT["free_bytes_after"] - RESULT["free_bytes_before"] == 15646515200
    assert RESULT["free_bytes_after"] >= RESULT["target_available_bytes"] == 21953123664
    assert RESULT["free_bytes_after"] - RESULT["target_available_bytes"] == 182307504
    assert FINAL["space"]["authoritative_measurement"] == "global_before_after"


def test_eighteen_authorized_records_remain_present():
    audit_ids = {row["record_id"] for row in AUDIT["candidate_records"]}
    removed = {row["record_id"] for row in RESULT["removed"]}
    for record_id in audit_ids - removed:
        output = subprocess.check_output(["docker", "buildx", "du", "--builder", "default", "--filter", f"id={record_id}", "--verbose"], text=True)
        assert f"ID:           {record_id}" in output


def test_protected_resources_and_checkpoint_are_unchanged():
    protected = FINAL["protected_resources_after"]
    assert protected["protected_terminal_records_present"] == 12
    assert protected["protected_images_present"] == 9
    assert len(subprocess.check_output(["docker", "ps", "-a", "-q"], text=True).splitlines()) == protected["containers"] == 26
    assert len(subprocess.check_output(["docker", "volume", "ls", "-q"], text=True).splitlines()) == protected["volumes"] == 13
    assert FINAL["checkpoint"]["weight_shards_present"] == 0
    assert FINAL["checkpoint"]["download_authorized"] is False
    assert FINAL["gpu_used"] is False and FINAL["inferences"] == 0


def test_no_additional_prune_is_authorized():
    assert CONSUMED["additional_prune_authorized"] is False
    assert CONSUMED["weights_downloaded"] is False and CONSUMED["gpu_used"] is False
