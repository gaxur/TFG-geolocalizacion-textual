"""Prueba los diagnósticos de contenido con recibos de cierre sintéticos."""

from importlib.util import find_spec
import json
from pathlib import Path

import pytest


@pytest.mark.parametrize(("changes", "postflight_changes", "has_receipt", "source_format", "expected"), [
    ({}, {}, True, "v7", ("F53_INVALID_REFERENCE", "unknown_reference")),
    ({"json_error_code": "budget_overflow"}, {}, True, "v7", ("F53_EXPANSION_FAILED", "budget_overflow")),
    ({"json_validation": "syntax_error"}, {}, True, "v7", ("F53_OUTPUT_INVALID", "syntax_error")),
    ({"json_validation": "schema_error"}, {}, True, "v7", ("F53_OUTPUT_INVALID", "schema_error")),
    ({"stop_reason": "token_limit"}, {}, True, "v7", ("F53_GENERATION_FAILED", "token_limit")),
    ({"observed_eos_allowed": False}, {}, True, "v7", ("F53_GENERATION_FAILED", "invalid_eos")),
    ({"forbidden_token_ids": [151667]}, {}, True, "v7", ("F53_GENERATION_FAILED", "forbidden_tokens")),
    ({}, {}, False, "v7", ("F53_WORKER_FAILED", "El worker salió con código 1 sin recibo de generación.")),
    ({}, {"worker_close_verified": False}, True, "v7", None),
    ({}, {"stop_reason": "host_resource_guard"}, True, "v7", None),
    ({}, {"timed_out": True}, True, "v7", None),
    ({"operation_sha256": "otro"}, {}, True, "v7", None),
    ({"json_validation": "valid"}, {}, True, "v7", None),
    ({}, {}, True, "v6", None),
])
def test_failure_reason_preserves_postflight_and_old_contract(
    tmp_path, monkeypatch, changes, postflight_changes, has_receipt, source_format, expected,
):
    from src import tfg_phase0

    if find_spec("research") is None:
        pytest.skip("Runtime nativo DQ56 no instalado")
    spec = find_spec("research.dq_supervised_qwen_cpu")
    if spec is None:
        pytest.skip("Puerto nativo Qwen CPU no instalado")
    runtime = Path(spec.origin).parents[1]
    pgx = Path(__file__).resolve().parents[2] / "TFG-geolocalizacion-textual-maplibre-pgx"
    monkeypatch.setattr(tfg_phase0, "__path__", [*tfg_phase0.__path__,
                        *(str(path / "src/tfg_phase0") for path in (runtime, pgx))])
    from backend.atlas_api.dialogue_refinement_native import f53_failure
    from src.tfg_phase0.f53_budgeted_contract import FORMAT, GROUNDED_FORMAT

    key = "a" * 64
    cache = {"input_tokens": 1058, "max_cache_len": 1826, "implementation": "static", "disable_compile": True}
    schema_sha = "b" * 64
    operation = {"input": {"native_format": GROUNDED_FORMAT if source_format == "v7" else FORMAT,
                           "native_schema_sha256": schema_sha}, "f53_static_cache": cache}
    verdict = tmp_path / "state" / key / "verdict.json"
    verdict.parent.mkdir(parents=True)
    verdict.write_text(json.dumps({"status": "FAILED", "monitor_verified": True, "stop_reason": None}))
    receipt = {"operation_sha256": key, "native_schema_sha256": schema_sha, "static_cache": cache,
               "generated_ids": [151645], "output_tokens": 1, "stop_reason": "eos", "parser_can_end": True,
               "observed_eos_allowed": True, "forbidden_token_ids": [], "json_validation": "compact_contract_error",
               "json_error_code": "unknown_reference", **changes}
    if has_receipt:
        output = tmp_path / "execution/f53-completion.json"
        output.parent.mkdir()
        output.write_text(json.dumps(receipt))
    postflight = {"policy_compliant": False, "stop_reason": None, "timed_out": False, "worker_close_verified": True,
                  "resource_release_verified": True, "cuda_pids": [],
                  "process": {"exit_code": 1, "oom_killed": False}, **postflight_changes}
    assert f53_failure(operation, {"operation_sha256": key}, tmp_path, {"status": "FAILED"}, postflight) == expected
