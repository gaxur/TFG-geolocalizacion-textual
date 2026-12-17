import ast
from pathlib import Path

from importlib import import_module

build_command = import_module("fases.05_experimentos.DialogueVPR.scripts.run_dq_dev2_qwen_adapter").build_command


ROOT=Path(__file__).resolve().parents[4]
def test_qwen_adapter_startup_is_cpu_only(tmp_path,capsys):
    import sys
    main = import_module("fases.05_experimentos.DialogueVPR.scripts.run_dq_dev2_qwen_adapter").main
    old=sys.argv;sys.argv=['adapter','--check-startup']
    try:assert main()==0
    finally:sys.argv=old
    assert 'models_loaded' in capsys.readouterr().out
    command=build_command(worker=tmp_path/'worker.py',request=tmp_path/'request.json',model_path=tmp_path/'model',output=tmp_path/'out.json');assert command[1].endswith('worker.py') and '--model-path' in command
def test_qwen_adapter_validates_before_subprocess_and_has_no_model_imports():
    source=(ROOT/'fases/05_experimentos/DialogueVPR/scripts/run_dq_dev2_qwen_adapter.py').read_text();assert source.index('validate_authorization')<source.index('subprocess.run');assert source.index('model_manifest_sha256')<source.index('subprocess.run');tree=ast.parse(source);imports={(x.module or '') for x in ast.walk(tree) if isinstance(x,ast.ImportFrom)};assert not any(x.startswith(('torch','transformers','src.tfg_phase0.f5_text_transform')) for x in imports);assert "f'{call.call_id}.json'" in source
