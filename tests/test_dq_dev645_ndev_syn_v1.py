import importlib.util
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("dqdev645", ROOT / "scripts/validate_dq_dev645_ndev_syn_v1.py")
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(MODULE)


def test_prefreeze_artifacts_are_valid_and_fail_closed():
    report = MODULE.validate(ROOT)
    assert report["status"] == "NDEV_SYN_V1_PREFREEZE_VALID_BLOCKED_DESCRIPTIONS"
    assert report["selected_locations"] == 6
    assert report["frozen_queries"] == 0
    assert report["minimum_pairwise_observer_distance_m"] >= 30.0
    assert report["ct2l_effective_calls"] == 0
    assert report["v9b_effective_inferences"] == 0


def test_inference_manifest_contains_no_gt_or_reference_identity():
    manifest = json.loads((ROOT / "config/ndev_syn_v1_inference.pending.json").read_text())
    assert not (MODULE.walk_keys(manifest) & MODULE.GT_KEYS)
    encoded = json.dumps(manifest)
    assert "MAPILLARY-" not in encoded
    assert "MADP_MADRID" not in encoded
    assert "image_id" not in encoded


def test_private_evaluation_manifest_is_exploratory_and_uncertain():
    manifest = json.loads((ROOT / "config/ndev_syn_v1_evaluation.private.pending.json").read_text())
    assert manifest["scientific_classification"] == "synthetic_development"
    assert all(row["gt"]["uncertainty"]["reported_accuracy_m"] is None for row in manifest["locations"])
    assert all(row["supporting_evidence"]["d111"]["final_decision"] == "accept" for row in manifest["locations"])
