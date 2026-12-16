"""DQ4 y DQ6. Contrastar el archivo sin invocar Docker ni leer el estado del host."""
import hashlib
from importlib import import_module
import json
import os
from pathlib import Path

import pytest

ARCHIVE = Path(__file__).resolve().parents[4] / "fases/05_experimentos/DialogueVPR/Archivo"
PACKAGE = "fases.05_experimentos.DialogueVPR.Archivo"


def load(name):
    return json.loads((ARCHIVE / name).read_bytes())


IMAGES = load("dq_pilot4_docker_recovery_audit.json")
REMOVAL_FILE = ARCHIVE / "dq_pilot4_docker_image_removal_authorization.template.json"
REMOVAL = load(REMOVAL_FILE.name)
ROOTS = load("dq_pilot6_browser_buildkit_roots.json")
PRUNE_FILE = ARCHIVE / "dq_pilot6_buildkit_prune_authorization.template.json"
PRUNE = load(PRUNE_FILE.name)


def test_pending_templates_cannot_authorize_actions(tmp_path):
    removal = import_module(PACKAGE + ".remove_dq_pilot4_docker_images")
    prune = import_module(PACKAGE + ".prune_dq_pilot6_buildkit_records")
    with pytest.raises(SystemExit, match="no se eliminó nada"):
        removal.load_authorization(REMOVAL_FILE)
    with pytest.raises(SystemExit, match="no se ejecutó prune"):
        prune.load_authorization(PRUNE_FILE, tmp_path / "audit", tmp_path / "roots")


@pytest.fixture(scope="module")
def audit():
    path = os.environ.get("DQ_PILOT6_AUDIT")
    if not path:
        pytest.skip("Falta el acta histórica DQ6. Sin consultas al Docker actual.")
    raw = Path(path).read_bytes()
    assert hashlib.sha256(raw).hexdigest() == PRUNE["audit_sha256"]
    return json.loads(raw)


def test_audit_protects_scientific_images_containers_and_volumes():
    protected = IMAGES["classification"]["A_PROTECTED"]
    assert protected["containers_protected"] is True and protected["volumes_protected"] is True
    assert "sha256:0775ff6757f13f28c9950eff2d2ee6a2bf9f8f6bb465e2946453dce8f1caff72" in protected["notable_images"]
    assert "sha256:0e7d364ee7ccddfe59c2d38fa52fdc3e60197c05a8915442c630569839e8f7df" in protected["notable_images"]


def test_phase_one_is_closed_owned_browser_image_list_only():
    candidates = IMAGES["phase_1_minimal_candidate_ids"]
    reserves = IMAGES["phase_1_reserve_candidate_ids"]
    assert len(candidates) == 21 and len(reserves) == 5
    assert not set(candidates) & set(reserves)
    assert REMOVAL["allowed_image_ids"] == candidates
    assert REMOVAL["expected_labels"] == {"com.docker.compose.project": "atlas-app-test", "com.docker.compose.service": "browser-check", "com.docker.compose.version": "5.0.2"}
    assert REMOVAL["require_zero_tags"] is REMOVAL["require_zero_digests"] is REMOVAL["require_zero_containers"] is True


def test_estimate_exceeds_target_but_is_not_claimed_as_guaranteed():
    estimates = IMAGES["estimates"]
    assert estimates["expected_available_after_phase_1_if_fully_realized_bytes"] >= IMAGES["space"]["required_available_bytes"]
    assert estimates["expected_margin_over_required_bytes"] > 0
    assert estimates["physical_recovery_guaranteed"] is False
    assert IMAGES["execution_policy"]["measure_after_each_image"] is True


def test_build_cache_is_review_only_and_requires_separate_authorization():
    review = IMAGES["classification"]["B_REVIEW_REQUIRED"]
    assert review["first_phase_included"] is False
    assert {row["id"] for row in review["resources"]} == {"qby2hwatbeemflt2h5rxz0opi", "snjrcv1msr6htvqw8wef6bhmf", "vt7df4ed6k58l1td3xx193dlo", "1k0k1bry5dqey172obbqf0xc6"}
    assert IMAGES["execution_policy"]["phase_2_build_cache_requires_separate_authorization"] is True


def test_authorization_is_pending_and_forbids_force_and_other_resources():
    assert REMOVAL["approved"] is False
    assert all(REMOVAL[key] is False for key in ("force_removal_permitted", "containers_permitted", "volumes_permitted", "build_cache_permitted", "other_images_permitted"))
    assert REMOVAL["authorization_consumed"] is False and REMOVAL["reusable"] is False


def test_preflight_contract_requires_exact_runtime_reinspection():
    source = (ARCHIVE / "remove_dq_pilot4_docker_images.py").read_text()
    assert "inspect_candidate(image_id, labels)" in source
    assert "container_references_present" in source
    assert '["docker", "image", "rm", image_id]' in source
    assert '"--force"' not in source


def test_audit_reconstructs_exact_closed_set_without_protected_overlap(audit):
    assert audit["build_count"] == 21
    assert audit["candidate_record_count"] == 189
    assert audit["protected_overlap"] == []
    assert audit["all_candidates_eligible"] is True
    assert len({row["record_id"] for row in audit["candidate_records"]}) == 189
    assert all(row["eligible"] and row["reclaimable"] and not row["shared"] for row in audit["candidate_records"])
    assert all(row["external_children"] == [] for row in audit["candidate_records"])


def test_each_build_has_leaf_to_root_chain_and_common_base_is_excluded(audit):
    common = ROOTS["common_protected_base_record"]
    for chain in audit["chains"]:
        assert len(chain["record_ids_leaf_to_root"]) == 10
        assert chain["record_ids_leaf_to_root"][-1] == common
        assert len(chain["candidate_record_ids_leaf_to_root"]) == 9
        assert common not in chain["candidate_record_ids_leaf_to_root"]


def test_sizes_and_viability_are_conservative_not_guaranteed(audit):
    assert audit["logical_candidate_bytes"] == 16417488869
    assert audit["conservative_candidate_bytes"] == 16414469869
    assert audit["physical_recovery_guaranteed"] is False
    assert audit["projected_available_conservative_bytes"] > audit["target_available_bytes"]
    assert audit["execution"] == {"prune_run": False, "docker_modified": False, "weights_downloaded": False, "gpu_used": False}


def test_protected_terminals_include_reserve_and_tagged_images():
    assert len(ROOTS["protected_terminal_records"]) == 12
    assert "v8ahfcnfsxanedx0t93qf084z" in ROOTS["protected_terminal_records"]
    assert "zna7myc77sar08r25go07pu36" in ROOTS["protected_terminal_records"]
    assert ROOTS["execution"]["prune_permitted"] is False


def test_authorization_template_is_pending_and_exactly_bound():

    assert PRUNE["approved"] is False
    assert len(PRUNE["audit_sha256"]) == 64
    assert PRUNE["roots_sha256"] == hashlib.sha256((ARCHIVE / "dq_pilot6_browser_buildkit_roots.json").read_bytes()).hexdigest()
    assert PRUNE["allowed_record_count"] == 189
    assert all(PRUNE[key] is False for key in ("prune_all_permitted", "global_prune_permitted", "images_permitted", "containers_permitted", "volumes_permitted", "other_records_permitted", "weights_download_permitted", "gpu_permitted"))


def test_preflight_implementation_is_exact_and_non_expanding():
    source = (ARCHIVE / "prune_dq_pilot6_buildkit_records.py").read_text()
    assert 'set(records)!={row["record_id"] for row in audit["candidate_records"]}' in source
    assert 'f"id={record_id}"' in source
    assert 'f"parents={record_id}"' in source
    assert '"--all"' not in source
    assert 'external_children' in source


def test_pending_authorization_remains_unapproved():
    assert PRUNE["approved"] is False and PRUNE["authorization_consumed"] is False
