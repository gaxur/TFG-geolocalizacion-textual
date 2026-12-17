import json
from pathlib import Path


ROOT=Path(__file__).resolve().parents[4]
def test_authorizer_and_supervisor_are_preload_and_request_stays_pending():
    request=json.loads((ROOT/'fases/05_experimentos/VLM/config/d1151_semantic_evaluators_gpu.request.json').read_text());assert request['approved'] is False and request['gpu_authorized'] is False
    authorizer=(ROOT/'fases/05_experimentos/VLM/scripts/prepare_d1152_gpu_authorization.py').read_text();supervisor=(ROOT/'fases/05_experimentos/VLM/scripts/run_d1152_gpu_supervisor.py').read_text()
    assert 'from_pretrained' not in authorizer and 'import torch' not in authorizer
    assert supervisor.index('probe(a.runtime_output_parent)')<supervisor.index('runpy.run_path')
    assert 'os.fsync' in supervisor and 'import torch' not in supervisor and 'import xgrammar' not in supervisor
