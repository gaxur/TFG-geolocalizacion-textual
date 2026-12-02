"""Envoltorio de identidad DQ47; tokenización y generación DQ38 vía DQ32 intactas."""
import argparse
import json
import os
from pathlib import Path
import signal

from scripts import dq_pilot47_e0_contract as contract
from scripts.dq_pilot32_e0_contract import LIMITS, digest, require, write
from scripts.run_dq_pilot32_qwen_e0_worker import generate, tokenize  # Mismas funciones importadas en DQ38.


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--validate-only', action='store_true')
    args = parser.parse_args()
    os.umask(0o077)
    package, model, output, code = map(Path, ('/pilot', '/model', '/output', '/code'))
    require(all(os.environ.get(k) == '1' for k in ('HF_HUB_OFFLINE', 'TRANSFORMERS_OFFLINE'))
            and 'HF_DEACTIVATE_ASYNC_LOAD' not in os.environ, 'entorno offline y cargador histórico obligatorios')
    if args.validate_only:
        require(os.environ.get('NVIDIA_VISIBLE_DEVICES') == 'void' and os.environ.get('CUDA_VISIBLE_DEVICES') == ''
                and not list(Path('/dev').glob('nvidia*')), 'aislamiento CPU obligatorio')
        request = contract.validate(package, model, code, runtime=True)
        from transformers import AutoTokenizer, __version__
        _, tokens = tokenize(AutoTokenizer.from_pretrained(model, local_files_only=True, trust_remote_code=False), request)
        print(json.dumps(dict(accepted=True, model_loaded=False, gpu_used=False, session_id=request['session_id'],
                              operation_id=request['attempt_id'], input_tokens=tokens, prompt_sha256=request['prompt_sha256'],
                              transformers_version=__version__, template_no_thinking_verified=True)))
        return
    signal.signal(signal.SIGALRM, lambda *_: os._exit(124))
    signal.alarm(LIMITS['timeout_seconds'])
    request = contract.validate(package, model, code, runtime=True, execute=True, verify_weights=True)
    binding = dict(session_id=request['session_id'], operation_id=request['attempt_id'],
                   operation_sha256=contract.pending(package)['operation_sha256'])
    write(output/'worker-started.json', binding)
    generate(request, model, output)
    write(output/'attempt-result-binding.json', {**binding, 'result_sha256': digest((output/'qwen-e0.json').read_bytes())})


if __name__ == '__main__':
    main()
