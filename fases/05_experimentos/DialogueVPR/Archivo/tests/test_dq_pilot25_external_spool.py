import hashlib, json
import pytest
from importlib import import_module

spool_module = import_module("fases.05_experimentos.DialogueVPR.dq_pilot_external_spool_v1")
DQPilotExternalSpoolExecutionPort = spool_module.DQPilotExternalSpoolExecutionPort
ExternalSpoolError = spool_module.ExternalSpoolError
atomic, sha = spool_module.atomic, spool_module.sha


def operation(tmp_path):
    root = tmp_path / "operation"
    media = root / "media"
    media.mkdir(parents=True)
    image = media / "I1.jpg"
    image.write_bytes(b"image")
    image_sha = hashlib.sha256(b"image").hexdigest()
    request = {
        "request_id": "dq-pilot13-round-request-sha256-" + "a" * 64,
        "images": [{"image_ref": "I1", "logical_path": "media/I1.jpg", "sha256": image_sha, "size_bytes": 5}],
    }
    atomic(root / "request.json", request)
    return root


def result(spool, root, projection):
    request_sha = sha(root / "request.json")
    projection = {
        **projection,
        "request_sha256": request_sha,
        "reasoning_public": False,
        "private_output_retained": True,
    }
    target = spool / "results" / json.loads((root / "request.json").read_text())["request_id"]
    atomic(target / "generation-projection.json", projection)
    atomic(
        target / "terminal-commit.json",
        {"request_sha256": request_sha, "projection_sha256": sha(target / "generation-projection.json")},
    )


def test_spool_publishes_and_consumes_terminal_projection(tmp_path):
    root = operation(tmp_path)
    spool = tmp_path / "spool"
    port = DQPilotExternalSpoolExecutionPort(spool_root=spool, timeout_seconds=1, poll_seconds=0.01)
    result(spool, root, {"status": "generated", "question": "Question?"})
    projection = port.execute(request_path=root / "request.json", operation_root=root)
    assert projection["question"] == "Question?"
    assert (root / "runtime/external-terminal-commit.json").is_file()


def test_spool_timeout_is_fail_closed_without_retry(tmp_path):
    root = operation(tmp_path)
    port = DQPilotExternalSpoolExecutionPort(
        spool_root=tmp_path / "spool", timeout_seconds=0.02, poll_seconds=0.01
    )
    with pytest.raises((ExternalSpoolError, ValueError), match="no se reintenta|timeouts"):
        port.execute(request_path=root / "request.json", operation_root=root)
