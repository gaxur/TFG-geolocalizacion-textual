import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[4]


def test_d1145_authorizer_preserves_request_and_binds_overlays():
    source = (ROOT / "fases/05_experimentos/VLM/scripts/prepare_d1145_gpu_authorization.py").read_text()
    assert "request_remains_unmodified_pending" in source
    assert '"read_only": True' in source
    assert "/workspace/config/d1143_quality_validation_gpu.request.json" in source
    assert "/workspace/scripts/run_d1143_xgrammar_quality_gpu_worker.py" in source
    assert "from_pretrained" not in source and "import torch" not in source


def test_d1144_request_remains_pending():
    request = json.loads((ROOT / "fases/05_experimentos/VLM/config/d1144_quality_gpu_recovery.request.json").read_text())
    assert request["status"] == "pending_explicit_authorization"
    assert request["approved"] is False
    assert request["gpu_authorized"] is False


def test_d1145_supervisor_probes_output_before_importing_wrapper():
    source = (ROOT / "fases/05_experimentos/VLM/scripts/run_d1145_gpu_supervisor.py").read_text()
    assert source.index("durable_probe(args.runtime_output_parent)") < source.index("runpy.run_path")
    assert "os.fsync" in source
    assert '"torch" in sys.modules' in source
    assert "import torch" not in source and "import xgrammar" not in source
