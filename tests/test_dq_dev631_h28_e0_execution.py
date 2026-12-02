import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[1]


def load():
    path = ROOT / "scripts/run_dq_dev631_h28_e0.py"
    spec = importlib.util.spec_from_file_location("dq631", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def args(tmp_path):
    return SimpleNamespace(qwen_model=tmp_path / "qwen", project_resources=tmp_path / "resources", clip_weights=tmp_path / "clip.pt", cache_root=tmp_path / "cache", visual_model=tmp_path / "vlm", xgrammar_site=tmp_path / "site")


def test_three_commands_are_distinct_gpu_offline_containers(tmp_path):
    module = load(); value = args(tmp_path); root = tmp_path / "run"; root.mkdir()
    qwen = module.qwen_command(value, root / "qwen-request.json", root / "qwen.json")
    ct2l = module.ct2l_command(value, root / "ct2l-request.json", root / "ranking.json")
    visual = module.visual_command(value, root, root / "auth.json", root)
    for command in (qwen, ct2l, visual):
        assert command[:5] == ["docker", "run", "--rm", "--gpus", "all"]
        assert ["--network", "none"] == command[command.index("--network"):command.index("--network") + 2]
    assert "run_dialogue_freetext_worker.py" in " ".join(qwen)
    assert "run_mvp_dialogue_worker.py" in " ".join(ct2l)
    assert "run_dq_dev631_visual_container.py" in " ".join(visual)


def test_visual_entrypoint_publishes_permissions_without_dynamic_rewrite():
    source = (ROOT / "scripts/run_dq_dev631_visual_container.py").read_text()
    assert "finally:" in source and "publish_permissions()" in source
    assert "runpy.run_path" in source and ".replace(" not in source
    assert "0o644" in source


def test_supervisor_has_zero_retry_and_stops_on_stage_failure():
    source = (ROOT / "scripts/run_dq_dev631_h28_e0.py").read_text()
    assert '"automatic_retries": 0' in source
    assert source.count("run_command(") >= 4
    assert "return 2" in source
    assert '"human_answers": 0' in source and '"e1_executed": False' in source
    assert "retry" not in source.casefold().replace("automatic_retries", "")


def test_authorization_contract_is_exact_and_one_shot():
    source = (ROOT / "scripts/run_dq_dev631_h28_e0.py").read_text()
    for fragment in ('"maximum_calls": 3', '"maximum_model_loads": 3', '"qwen_text_calls": 1', '"ct2l_calls": 1', '"qwen3_vl_calls": 1', '"human_answers_permitted": False', '"e1_permitted": False'):
        assert fragment in source
    assert '"authorization_consumed": True' in source


def test_dry_run_does_not_create_output_or_attempt(tmp_path, monkeypatch):
    module = load()
    plan = {"description": {"literal": "Descripción"}}
    auth = {"contract_version": "dq-dev631-h28-e0-authorization-v1"}
    profile = {}
    monkeypatch.setattr(module, "validate", lambda unused: (plan, auth, profile))
    parsed = SimpleNamespace(**vars(args(tmp_path)), mode="dry-run", output_root=tmp_path / "absent")
    monkeypatch.setattr(module.argparse.ArgumentParser, "parse_args", lambda self: parsed)
    assert module.main() == 0
    assert not parsed.output_root.exists() and not (parsed.output_root / "attempt.json").exists()
