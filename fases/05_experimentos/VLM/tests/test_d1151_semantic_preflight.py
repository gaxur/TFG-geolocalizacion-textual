import ast
import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[4]
REQUEST = json.loads((ROOT / "fases/05_experimentos/VLM/config/d1151_semantic_evaluators_gpu.request.json").read_text())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_request_is_pending_bounded_and_hash_bound():
    assert REQUEST["status"] == "pending_explicit_authorization"
    assert REQUEST["approved"] is False and REQUEST["gpu_authorized"] is False
    assert REQUEST["execution"]["relevance_calls"] == 50
    assert REQUEST["execution"]["representativeness_calls"] == 27
    assert REQUEST["execution"]["maximum_inferences"] == 77
    assert REQUEST["execution"]["retries"] == 0
    assert REQUEST["fixture"]["proxy_exterior_host_abstentions"] == 23
    assert not any(REQUEST["constraints"].values())
    identities = {
        "fixture_sha256": Path("/tmp/opencode/d1151-semantic-fixture-v1/fixture.json"),
        "semantic_policy_sha256": ROOT / "config/d1151_semantic_evaluators_policy.json",
        "relevance_schema_sha256": ROOT / "schemas/d115_stable_relevance_observation.schema.json",
        "suitability_schema_sha256": ROOT / "schemas/d1151_visual_suitability_observation.schema.json",
        "association_context_schema_sha256": ROOT / "schemas/d1151_association_context.schema.json",
        "association_prediction_schema_sha256": ROOT / "schemas/d1151_association_prediction.schema.json",
        "contract_sha256": ROOT / "research/semantic_visual_contracts_d1151.py",
        "worker_core_sha256": ROOT / "research/semantic_visual_worker_d1151.py",
        "gpu_worker_sha256": ROOT / "scripts/run_d1151_semantic_gpu_worker.py",
        "wrapper_sha256": ROOT / "scripts/run_d1151_xgrammar_semantic_gpu_worker.py",
    }
    assert all(REQUEST["identity"][key] == sha(path) for key, path in identities.items())
    assert REQUEST["identity"]["d1151_contract_preflight_sha256"] == sha(Path("/tmp/opencode/d1151-semantic-contracts-cpu-v4/preflight.json"))


def test_worker_and_wrapper_are_fail_closed_and_isolated():
    worker = (ROOT / "scripts/run_d1151_semantic_gpu_worker.py").read_text()
    wrapper = (ROOT / "scripts/run_d1151_xgrammar_semantic_gpu_worker.py").read_text()
    assert "maximum_inferences\":77" in worker.replace(" ", "")
    assert "max_new_tokens=96" in worker
    assert "do_sample=False" in worker
    assert "planned_tasks" in worker and "len(tasks) != 77" in worker
    assert "runtime_check_only" in wrapper and "cuda_initialized" in wrapper
    assert "lmformatenforcer" not in worker.casefold() + wrapper.casefold()
    tree = ast.parse(worker)
    imports = {(node.module or "") for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)}
    assert not any(name.startswith(("backend", "research.mapillary_evidence_selector_v2")) for name in imports)
    assert not any(isinstance(n, ast.Constant) and n.value in ('fases.03_catalogo.Mapillary.mapillary_evidence_selector_v2',) for n in ast.walk(tree))
