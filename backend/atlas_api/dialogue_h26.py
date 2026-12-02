"""Identidad de la intervención de carga de CrossText2Loc en H26."""

from hashlib import sha256
import json

H26_SESSION = "7ba87f0f-d712-4e4b-8b3b-dc0f9f589224"
B10_OPERATION = "6e01d4ef-0781-4552-8b35-5a5ce897f32a"
CT2L_TEXT_LOADER = "direct_mmap_text"
CT2L_TEXT_VALIDATION = "ct2l-text-loader-validation.json"
Q1_STOP_OPERATION = "e3c473ad-a623-43ed-8aca-01101e707399"
DQ_THP_VALIDATION = "dq-h26-thp-validation.json"
Q1_THP_STOP_OPERATION = "f4a23a73-5696-4e1b-bc0c-97edb202c513"
DQ_PARALLEL_VALIDATION = "dq-h26-parallel-validation.json"
Q1_PARALLEL_STOP_OPERATION = "54254255-b212-42aa-b0d9-8b7e407bf27d"
DQ_MLP_VALIDATION = "dq-prefill-mlp512-e2e/validation.json"


def validate_h26_prefill_profile(root, validation, worker_sha, runtime_sha, helper_sha):
    """Vincula la sonda multimodal al worker sellado para la Q1 sucesora."""
    proof = (root / DQ_MLP_VALIDATION).with_name("equivalence.json").read_bytes()
    equivalence = json.loads(proof)
    if (validation != {
        "status": "PASS_DQ_TEXT_PREFILL_MLP", "token_block": 512, "worker_sha256": worker_sha,
        "runtime_sha256": runtime_sha, "helper_sha256": helper_sha,
        "equivalence_sha256": sha256(proof).hexdigest(),
    } or equivalence["status"] != "PASS_DQ_TEXT_PREFILL_MLP" or equivalence["equality"] != {
        key: True for key in ("trace", "cache", "logits", "vision", "tokens", "rope_delta")
    } or max(equivalence["optimized"]["mlp_calls"]) != 512):
        raise ValueError("La equivalencia multimodal no corresponde al prefill de Q1")
