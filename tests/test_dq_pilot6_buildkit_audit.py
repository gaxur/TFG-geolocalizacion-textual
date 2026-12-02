import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AUDIT_PATH = Path("/tmp/opencode/dq-pilot6-buildkit-audit-v1/audit.json")
AUDIT = json.loads(AUDIT_PATH.read_text())
ROOTS = json.loads((ROOT / "config/dq_pilot6_browser_buildkit_roots.json").read_text())
AUTH = json.loads((ROOT / "config/dq_pilot6_buildkit_prune_authorization.template.json").read_text())


def test_audit_reconstructs_exact_closed_set_without_protected_overlap():
    assert AUDIT["build_count"] == 21
    assert AUDIT["candidate_record_count"] == 189
    assert AUDIT["protected_overlap"] == []
    assert AUDIT["all_candidates_eligible"] is True
    assert len({row["record_id"] for row in AUDIT["candidate_records"]}) == 189
    assert all(row["eligible"] and row["reclaimable"] and not row["shared"] for row in AUDIT["candidate_records"])
    assert all(row["external_children"] == [] for row in AUDIT["candidate_records"])


def test_each_build_has_leaf_to_root_chain_and_common_base_is_excluded():
    common = ROOTS["common_protected_base_record"]
    for chain in AUDIT["chains"]:
        assert len(chain["record_ids_leaf_to_root"]) == 10
        assert chain["record_ids_leaf_to_root"][-1] == common
        assert len(chain["candidate_record_ids_leaf_to_root"]) == 9
        assert common not in chain["candidate_record_ids_leaf_to_root"]


def test_sizes_and_viability_are_conservative_not_guaranteed():
    assert AUDIT["logical_candidate_bytes"] == 16417488869
    assert AUDIT["conservative_candidate_bytes"] == 16414469869
    assert AUDIT["physical_recovery_guaranteed"] is False
    assert AUDIT["projected_available_conservative_bytes"] > AUDIT["target_available_bytes"]
    assert AUDIT["execution"] == {"prune_run": False, "docker_modified": False, "weights_downloaded": False, "gpu_used": False}


def test_protected_terminals_include_reserve_and_tagged_images():
    assert len(ROOTS["protected_terminal_records"]) == 12
    assert "v8ahfcnfsxanedx0t93qf084z" in ROOTS["protected_terminal_records"]
    assert "zna7myc77sar08r25go07pu36" in ROOTS["protected_terminal_records"]
    assert ROOTS["execution"]["prune_permitted"] is False


def test_authorization_template_is_pending_and_exactly_bound():
    import hashlib

    assert AUTH["approved"] is False
    assert AUTH["audit_sha256"] == hashlib.sha256(AUDIT_PATH.read_bytes()).hexdigest()
    assert AUTH["roots_sha256"] == hashlib.sha256((ROOT / "config/dq_pilot6_browser_buildkit_roots.json").read_bytes()).hexdigest()
    assert AUTH["allowed_record_count"] == 189
    assert all(AUTH[key] is False for key in ("prune_all_permitted", "global_prune_permitted", "images_permitted", "containers_permitted", "volumes_permitted", "other_records_permitted", "weights_download_permitted", "gpu_permitted"))


def test_preflight_implementation_is_exact_and_non_expanding():
    source = (ROOT / "scripts/prune_dq_pilot6_buildkit_records.py").read_text()
    assert 'set(records)!={row["record_id"] for row in audit["candidate_records"]}' in source
    assert 'f"id={record_id}"' in source
    assert 'f"parents={record_id}"' in source
    assert '"--all"' not in source
    assert 'external_children' in source


def test_pending_authorization_remains_unapproved():
    assert AUTH["approved"] is False and AUTH["authorization_consumed"] is False
