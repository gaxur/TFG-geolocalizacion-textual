"""Worker de recuperación manual. Inferencia delegada, intacta, a DQ-PILOT.32."""
import argparse
import json
import os
from pathlib import Path
import signal

from scripts.dq_pilot32_e0_contract import GEN, LIMITS, digest, require, write
from scripts.dq_pilot35_e0_recovery import VERSION, hashes, validate
from scripts.run_dq_pilot32_qwen_e0_worker import generate, tokenize


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--validate-only', action='store_true')
    parser.add_argument('--check-tokenizer', action='store_true')
    args = parser.parse_args()
    require(not args.check_tokenizer or args.validate_only, 'tokenizer-check solo CPU validation')
    os.umask(0o077)
    package, model, output = map(Path, ('/pilot', '/model', '/output'))
    for name in ('HF_HUB_OFFLINE', 'TRANSFORMERS_OFFLINE'):
        require(os.environ.get(name) == '1', 'modo offline ausente')
    if args.validate_only:
        request = validate(package, model, runtime_layout=True)
        result = dict(contract_version=VERSION+'-cpu-worker-validation-v1', accepted=True,
                      gpu_executed=False, model_loaded=False, attempt_id=request['attempt_id'],
                      prompt_sha256=request['prompt_sha256'], generation=GEN)
        if args.check_tokenizer:
            require(os.environ.get('NVIDIA_VISIBLE_DEVICES') == 'void' and os.environ.get('CUDA_VISIBLE_DEVICES') == '',
                    'aislamiento CPU obligatorio')
            from transformers import AutoTokenizer, __version__
            _, tokens = tokenize(AutoTokenizer.from_pretrained(model, local_files_only=True, trust_remote_code=False), request)
            result.update(input_tokens=tokens, transformers_version=__version__, template_no_thinking_verified=True)
        print(json.dumps(result))
        return
    signal.signal(signal.SIGALRM, lambda *_: os._exit(124))
    signal.alarm(LIMITS['timeout_seconds'])
    request = validate(package, model, execute=True)
    write(output/'worker-started.json', dict(session_id=request['session_id'], attempt_id=request['attempt_id'], stage='E0'))
    generate(request, model, output)  # Una llamada; mismos prompt, parámetros y código de inferencia.
    write(output/'attempt-result-binding.json', dict(contract_version=VERSION+'-result-binding-v1',
          session_id=request['session_id'], attempt_id=request['attempt_id'], attempt_number=2,
          **hashes(package), result_sha256=digest((output/'qwen-e0.json').read_bytes())))


if __name__ == '__main__':
    main()
