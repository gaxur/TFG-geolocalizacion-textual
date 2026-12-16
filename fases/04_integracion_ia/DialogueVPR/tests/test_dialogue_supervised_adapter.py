"""Reproyección offline de un terminal archivado y de las marcas de Qwen."""
import json
from pathlib import Path
from threading import Event

import pytest

from backend.atlas_api.dialogue_supervised import SupervisedStage, SupervisedWorkers
from backend.atlas_api.dialogue_workers import StageStopped, operation_for

ARCHIVE = Path(".runtime/dq-flex-batch-development/flexible/e1-cartographic-qwen/inbox/terminals")


def test_archived_stop_memory_does_not_publish_result(tmp_path):
    archive = next(ARCHIVE.glob("*.json"), None)
    if archive is None:
        pytest.skip("El terminal archivado es un recurso local fuera de Git")
    native = json.loads(archive.read_text())
    assert native["status"] == "STOPPED_MEMORY"
    payload = {"request": "replay"}
    operation = operation_for(native["session_id"], "text", 1, "archived", payload)
    operation["operation_id"] = native["operation_id"]
    phases = tmp_path / "phases"
    phases.mkdir()
    phase = {"operation_sha256": native["operation_sha256"], "phase": "load_begin",
             "monotonic_ns": 1, "memory": {}, "details": {}}
    (phases / "01-load_begin.json").write_text(json.dumps(phase))

    class Replay:
        def run(self, expected, plan, **kwargs):
            assert kwargs["output"] == tmp_path
            return native

    def project(_):
        pytest.fail("Un terminal detenido no debe proyectar una salida")

    def prepare(operation, payload, cancelled):
        return SupervisedStage(Replay(), native, {"operation_sha256": native["operation_sha256"]},
                               tmp_path, {}, "", operation["input_sha256"], project, dict)

    workers = SupervisedWorkers(prepare, None)
    terminal = workers.execute(operation, payload, Event())
    assert terminal["telemetry"]["phases"] == [phase]
    assert terminal["telemetry"]["supervisor_terminal"]["release"]["verified"]
    with pytest.raises(StageStopped, match="STOPPED_MEMORY"):
        workers.validate(operation, terminal)

