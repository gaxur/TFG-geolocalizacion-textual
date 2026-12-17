import ast
from pathlib import Path

from importlib import import_module

build_command = import_module("fases.05_experimentos.CT2L.scripts.run_dq_dev2_ct2l_adapter").build_command


ROOT=Path(__file__).resolve().parents[4]
def test_adapter_startup_is_cpu_only_and_command_is_explicit(tmp_path,capsys):
    import sys
    main = import_module("fases.05_experimentos.CT2L.scripts.run_dq_dev2_ct2l_adapter").main
    previous=sys.argv;sys.argv=['adapter','--check-startup']
    try:assert main()==0
    finally:sys.argv=previous
    assert 'models_loaded' in capsys.readouterr().out
    command=build_command(worker=tmp_path/'worker.py',request=tmp_path/'request.json',project_root=tmp_path,runtime_config=tmp_path/'runtime.json',region_config=tmp_path/'region.json',clip_weights=tmp_path/'clip.pt',cvg_utils_sha256='a'*64,output=tmp_path/'state.json');assert command[1].endswith('worker.py') and '--project-root' in command and '--output' in command
def test_adapter_validates_before_subprocess_and_has_no_model_imports():
    source=(ROOT/'fases/05_experimentos/CT2L/scripts/run_dq_dev2_ct2l_adapter.py').read_text();assert source.index('validate_authorization')<source.index('subprocess.run');assert source.index("call.worker_sha256")<source.index('subprocess.run');tree=ast.parse(source);imports={(node.module or '') for node in ast.walk(tree) if isinstance(node,ast.ImportFrom)};assert not any(x.startswith(('torch','transformers','src.tfg_phase0.crosstext2loc_runtime')) for x in imports)


def test_exhaustive_worker_validates_request_before_model_load():
    source=(ROOT/'fases/05_experimentos/CT2L/scripts/run_dq_dev2_exhaustive_ct2l_worker.py').read_text();assert source.index("request=json.loads")<source.index("CrossText2LocRetriever.load");assert source.index("request DQ-DEV.2 incompatible")<source.index("CrossText2LocRetriever.load");assert "k=253" in source and "candidate_count':253" in source


def test_adapter_publishes_call_named_artifact_for_generic_runner():
    source=(ROOT/'fases/05_experimentos/CT2L/scripts/run_dq_dev2_ct2l_adapter.py').read_text();assert "f'{call.call_id}.json'" in source;assert 'finalize_json_atomic(output_path=call_artifact' in source
