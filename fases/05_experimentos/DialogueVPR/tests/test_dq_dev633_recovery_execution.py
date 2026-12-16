import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[4]


def module():
    path = ROOT / "scripts/run_dq_dev633_h28_e0_recovery.py"
    spec = importlib.util.spec_from_file_location("dq633", path)
    value = importlib.util.module_from_spec(spec); spec.loader.exec_module(value); return value


def test_supervisor_is_limited_to_h28_e0_and_one_each():
    source = (ROOT / "scripts/run_dq_dev633_h28_e0_recovery.py").read_text()
    for fragment in ('"query_id": "H28"', '"stage": "E0"', '"maximum_calls": 3', '"maximum_model_loads": 3', '"qwen_text_calls": 1', '"ct2l_calls": 1', '"qwen3_vl_calls": 1', '"automatic_retries": 0', '"human_answers_permitted": False', '"e1_permitted": False'):
        assert fragment in source


def test_all_commands_receive_aligned_user(monkeypatch, tmp_path):
    value = module()
    monkeypatch.setattr(value.base, "qwen_command", lambda *args: ["docker", "run", "--rm", "qwen"])
    monkeypatch.setattr(value.base, "ct2l_command", lambda *args: ["docker", "run", "--rm", "ct2l"])
    monkeypatch.setattr(value.base, "visual_command", lambda *args: ["docker", "run", "--rm", "visual"])
    commands = value.commands(object(), tmp_path / "qreq", tmp_path / "qout", tmp_path / "creq", tmp_path / "cout", tmp_path / "package", tmp_path / "auth", tmp_path / "visual", 1000, 1000)
    assert all(command[:5] == ["docker", "run", "--rm", "--user", "1000:1000"] for command in commands.values())


def test_visual_placeholder_removed_only_immediately_before_worker():
    source = (ROOT / "scripts/run_dq_dev633_h28_e0_recovery.py").read_text()
    remove = source.index("visual_worker.rmdir()")
    ct2l = source.index("ranking=json.loads")
    visual = source.index('preview["qwen3_vl"]=')
    assert ct2l < remove < visual


def test_retry_and_fallback_are_absent():
    source = (ROOT / "scripts/run_dq_dev633_h28_e0_recovery.py").read_text()
    assert "while process.poll" not in source
    assert '"fallback_permitted": False' in source
    assert "fallback_executed" not in source and "run_fallback" not in source
    assert "automatic_retries" in source


def test_recovery_root_terminal_state_is_fail_closed_after_authorized_attempt():
    root = Path("/tmp/opencode/dq-dev632-v8-h28-e0-recovery-run-v1")
    assert root.is_dir() and (root / "attempt.json").is_file()
    attempt = json.loads((root / "attempt.json").read_text())
    assert attempt["authorization_consumed"] is True
    assert attempt["authorization_sha256"] == "41c761c6c381804564ba476ad16641f54724c301122247521d86f229de43913a"
    assert (root / "qwen-text/compiled-query.json").is_file()
    assert not (root / "ct2l/ranking.json").exists()
    assert not (root / "visual/worker/raw-output.json").exists()


def test_historical_authorization_is_not_reused():
    source = (ROOT / "scripts/run_dq_dev633_h28_e0_recovery.py").read_text()
    assert "c12d5322bb61a8ee57d53ecd3c606c81e7475db60dd83fb0c1e10ec076535fca" not in source
    assert "RECOVERY_MANIFEST_SHA256" in source
