import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AUDIT = json.loads((ROOT / "config/dq_pilot4_docker_recovery_audit.json").read_text())
AUTH = json.loads((ROOT / "config/dq_pilot4_docker_image_removal_authorization.template.json").read_text())


def test_audit_protects_scientific_images_containers_and_volumes():
    protected = AUDIT["classification"]["A_PROTECTED"]
    assert protected["containers_protected"] is True and protected["volumes_protected"] is True
    assert "sha256:0775ff6757f13f28c9950eff2d2ee6a2bf9f8f6bb465e2946453dce8f1caff72" in protected["notable_images"]
    assert "sha256:0e7d364ee7ccddfe59c2d38fa52fdc3e60197c05a8915442c630569839e8f7df" in protected["notable_images"]


def test_phase_one_is_closed_owned_browser_image_list_only():
    candidates = AUDIT["phase_1_minimal_candidate_ids"]
    reserves = AUDIT["phase_1_reserve_candidate_ids"]
    assert len(candidates) == 21 and len(reserves) == 5
    assert not set(candidates) & set(reserves)
    assert AUTH["allowed_image_ids"] == candidates
    assert AUTH["expected_labels"] == {"com.docker.compose.project": "atlas-app-test", "com.docker.compose.service": "browser-check", "com.docker.compose.version": "5.0.2"}
    assert AUTH["require_zero_tags"] is AUTH["require_zero_digests"] is AUTH["require_zero_containers"] is True


def test_estimate_exceeds_target_but_is_not_claimed_as_guaranteed():
    estimates = AUDIT["estimates"]
    assert estimates["expected_available_after_phase_1_if_fully_realized_bytes"] >= AUDIT["space"]["required_available_bytes"]
    assert estimates["expected_margin_over_required_bytes"] > 0
    assert estimates["physical_recovery_guaranteed"] is False
    assert AUDIT["execution_policy"]["measure_after_each_image"] is True


def test_build_cache_is_review_only_and_requires_separate_authorization():
    review = AUDIT["classification"]["B_REVIEW_REQUIRED"]
    assert review["first_phase_included"] is False
    assert {row["id"] for row in review["resources"]} == {"qby2hwatbeemflt2h5rxz0opi", "snjrcv1msr6htvqw8wef6bhmf", "vt7df4ed6k58l1td3xx193dlo", "1k0k1bry5dqey172obbqf0xc6"}
    assert AUDIT["execution_policy"]["phase_2_build_cache_requires_separate_authorization"] is True


def test_authorization_is_pending_and_forbids_force_and_other_resources():
    assert AUTH["approved"] is False
    assert all(AUTH[key] is False for key in ("force_removal_permitted", "containers_permitted", "volumes_permitted", "build_cache_permitted", "other_images_permitted"))
    assert AUTH["authorization_consumed"] is False and AUTH["reusable"] is False


def test_preflight_contract_requires_exact_runtime_reinspection():
    source = (ROOT / "scripts/remove_dq_pilot4_docker_images.py").read_text()
    assert "inspect_candidate(image_id, labels)" in source
    assert "container_references_present" in source
    assert '["docker", "image", "rm", image_id]' in source
    assert '"--force"' not in source


def test_execute_with_pending_template_cannot_authorize_removal():
    result = subprocess.run(
        [sys.executable, str(ROOT / "scripts/remove_dq_pilot4_docker_images.py"), "--authorization", str(ROOT / "config/dq_pilot4_docker_image_removal_authorization.template.json"), "--execute"],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    assert result.returncode != 0
    assert "no se eliminó nada" in result.stderr
