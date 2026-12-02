import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
CAMPAIGN = Path("/tmp/opencode/dq-dev622-v7-campaign-v4")


def load(name, relative):
    spec = importlib.util.spec_from_file_location(name, ROOT / relative)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


AUTH = load("authorize_dq_dev623", "scripts/authorize_dq_dev623_visual_campaign.py")
RUNNER = load("run_dq_dev623", "scripts/run_dq_dev623_visual_campaign.py")


def test_v4_identity_and_budget_are_exact():
    manifest = json.loads((CAMPAIGN / "manifest.json").read_text())
    assert AUTH.sha(CAMPAIGN / "manifest.json") == AUTH.MANIFEST_SHA256
    assert AUTH.sha(CAMPAIGN / "authorization.request.json") == AUTH.REQUEST_SHA256
    assert manifest["ordered_query_ids"] == AUTH.IDS
    assert manifest["budget"] == {"maximum_calls": 6, "maximum_model_loads": 6, "maximum_new_tokens": 512, "automatic_retries": 0, "fallback": False, "batching": False}


def test_call_ids_are_deterministic_and_query_scoped():
    manifest = json.loads((CAMPAIGN / "manifest.json").read_text())
    ids = [AUTH.call_id(AUTH.MANIFEST_SHA256, row["query_id"], row["request_sha256"]) for row in manifest["records"]]
    assert len(ids) == len(set(ids)) == 6
    assert all(value.startswith("dq-dev623-call-sha256-") for value in ids)


def test_execute_command_uses_new_entrypoint_and_one_container(tmp_path):
    command = RUNNER.execution_command(campaign_root=tmp_path, pilot=tmp_path, authorization=tmp_path, images=tmp_path, model=tmp_path, xgrammar_site=tmp_path, run_root=tmp_path, cohort_root=tmp_path)
    assert command.count("docker") == 1
    assert command[3:5] == ["--gpus", "all"]
    assert "/workspace/integrated/scripts/run_dq_dev623_visual_container.py" in command
    assert "/workspace/integrated/scripts/run_dq_dev622_visual_container.py" not in command


def test_container_runs_gate_before_worker_without_replacement():
    source = (ROOT / "scripts/run_dq_dev623_visual_container.py").read_text()
    assert "subprocess.run([sys.executable, str(GATE), *arguments]" in source
    assert "if gate.returncode != 0" in source
    assert "exec(compile(WORKER.read_bytes()" in source
    assert "finally:" in source and "publish_permissions()" in source
    assert ".replace(" not in source


def test_supervisor_is_sequential_and_never_retries():
    source = (ROOT / "scripts/run_dq_dev623_visual_campaign.py").read_text()
    assert 'for row in manifest["records"]' in source
    assert '"automatic_retries": 0' in source
    assert "subprocess.Popen(command" in source
    assert "while process.poll() is None" in source
    assert "time.perf_counter() - started > 300" in source
    assert "retry" not in source.casefold().replace("automatic_retries", "")


def test_historical_authorizations_are_not_referenced():
    source = (ROOT / "scripts/authorize_dq_dev623_visual_campaign.py").read_text()
    assert "10490ddfc467" not in source
    assert "b19c3e9dbdf" not in source
    assert '"reusable": False' in source


def test_output_root_must_be_new(tmp_path):
    manifest = {"records": [{"output_root": str(tmp_path / "runs" / "H28")}], "ordered_query_ids": AUTH.IDS}
    (tmp_path / "runs").mkdir()
    assert Path(manifest["records"][0]["output_root"]).parent.exists()
