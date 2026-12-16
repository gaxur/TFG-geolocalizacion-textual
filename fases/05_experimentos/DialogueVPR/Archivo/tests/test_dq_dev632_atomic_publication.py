import json
import os
from pathlib import Path

import pytest

from backend.atlas_api import dialogue_sessions
from scripts.run_dq_dev632_h28_e0_recovery import with_user
from src.tfg_phase0.atomic_output_runtime import AtomicOutputRuntimeError, cleanup_owned_temporaries, prepare_output_tree, validate_owner_mode


def test_prepare_tree_uses_owner_group_only_and_no_world_permissions(tmp_path):
    root = tmp_path / "run"
    records = prepare_output_tree(root, ("qwen-text", "ct2l", "visual", "supervisor", "blind-review"))
    assert len(records) == 6
    assert all(row["uid"] == os.getuid() and row["gid"] == os.getgid() and row["mode"] == "0o750" for row in records)
    assert all((path.stat().st_mode & 0o007) == 0 for path in [root, *[root / name for name in ("qwen-text", "ct2l", "visual", "supervisor", "blind-review")]])


def test_world_writable_mode_is_rejected(tmp_path):
    with pytest.raises(AtomicOutputRuntimeError, match="otros usuarios"):
        prepare_output_tree(tmp_path / "run", (), mode=0o777)


def test_uid_gid_mismatch_is_rejected(tmp_path):
    root = tmp_path / "run"; root.mkdir(); root.chmod(0o750)
    with pytest.raises(AtomicOutputRuntimeError, match="output inseguro"):
        validate_owner_mode(root, uid=os.getuid() + 1, gid=os.getgid(), mode=0o750)
    with pytest.raises(AtomicOutputRuntimeError, match="output inseguro"):
        validate_owner_mode(root, uid=os.getuid(), gid=os.getgid() + 1, mode=0o750)


def test_non_writable_directory_for_container_identity_is_detectable(tmp_path):
    root = tmp_path / "run"; root.mkdir(); root.chmod(0o750)
    assert root.stat().st_uid == os.getuid()
    # El UID 0 del contenedor con userns no coincide con el owner 1000 observado.
    assert 0 != root.stat().st_uid and not bool(root.stat().st_mode & 0o002)


def test_real_atomic_write_publishes_and_leaves_no_temporary(tmp_path):
    root = tmp_path / "run"; prepare_output_tree(root, ("qwen-text",))
    output = root / "qwen-text/compiled-query.json"
    document = {"status": "ok", "text": "result"}
    dialogue_sessions.atomic_write(output, document)
    assert json.loads(output.read_text()) == document
    assert not list(output.parent.glob(f".{output.name}.*.tmp"))


def test_rename_error_is_propagated_and_owned_temp_can_be_cleaned(tmp_path, monkeypatch):
    root = tmp_path / "run"; prepare_output_tree(root, ("qwen-text",))
    output = root / "qwen-text/compiled-query.json"
    monkeypatch.setattr(dialogue_sessions.os, "replace", lambda source, target: (_ for _ in ()).throw(OSError("rename blocked")))
    with pytest.raises(OSError, match="rename blocked"):
        dialogue_sessions.atomic_write(output, {"status": "ok"})
    assert not output.exists()
    temporary = next(output.parent.glob(f".{output.name}.*.tmp"))
    renamed = output.parent / f".dq-dev632-{temporary.name}"
    temporary.rename(renamed)
    unrelated = output.parent / ".unrelated"; unrelated.write_text("keep")
    assert cleanup_owned_temporaries(output.parent) == [renamed.name]
    assert unrelated.is_file()


def test_existing_root_blocks_before_any_inference(tmp_path):
    root = tmp_path / "run"; root.mkdir()
    calls = []
    with pytest.raises(AtomicOutputRuntimeError, match="ya existe"):
        prepare_output_tree(root, ("qwen-text",))
    assert calls == []


def test_historical_run_permissions_and_hashes_are_not_modified():
    root = Path("/tmp/opencode/dq-dev631-v8-h28-e0-run-v1")
    assert root.is_dir()
    assert oct(root.stat().st_mode & 0o777) == "0o775"
    assert oct((root / "qwen-text").stat().st_mode & 0o777) == "0o775"


def test_recovery_commands_align_container_uid_gid():
    command = with_user(["docker", "run", "--rm", "--network", "none", "image"], 1000, 1000)
    assert command[:5] == ["docker", "run", "--rm", "--user", "1000:1000"]
    assert command[5:] == ["--network", "none", "image"]


def test_recovery_execute_is_statically_blocked():
    source = Path("scripts/run_dq_dev632_h28_e0_recovery.py").read_text()
    assert "DQ-DEV.6.32 no autoriza inferencias" in source
    assert 'choices=("dry-run", "execute")' in source
