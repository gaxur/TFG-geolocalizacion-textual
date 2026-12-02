"""Worker de una sola operación. No se invoca desde el flujo FreeText legado."""
import os
import random
import signal
import time
from pathlib import Path

from scripts.dq_pilot32_e0_contract import (
    GEN, LIMITS, MODEL, RESOURCES, adapt, digest, equal, hashes, plan_for, read, require,
    validate_authorization, verify_snapshot, write,
)


def validate(package, model, *, verify_weights=True, execute=False):
    session = read(package / 'session.json')
    request = read(package / 'request.json')
    plan = read(package / 'plan.json')
    equal(request, adapt(read(package / 'legacy-request.json'), session), 'solicitud worker')
    equal(plan, plan_for(Path(plan['paths']['model']), plan['code_sha256'], hashes(package)['request_sha256']), 'plan')
    if execute:
        require(model == Path('/model') and package == Path('/pilot'), 'rutas no autorizadas')
        authorization = read(package / 'authorization.approved.json')
        validate_authorization(package, authorization)
        equal(read(package / 'claim.json'), {'session_id': request['session_id'], **hashes(package),
              'authorization_sha256': digest((package / 'authorization.approved.json').read_bytes())}, 'reserva')
    verify_snapshot(model, full=verify_weights)
    return request


def tokenize(tokenizer, request):
    cfg = request['generation']
    prompt = tokenizer.apply_chat_template([{'role': 'user', 'content': request['prompt']}],
                                           tokenize=False, add_generation_prompt=True,
                                           enable_thinking=cfg['enable_thinking'])
    require(prompt.rstrip().endswith('<think>\n\n</think>'), 'la plantilla no acredita modo sin razonamiento')
    inputs = tokenizer(prompt, return_tensors='pt', truncation=cfg['truncation'])
    size = inputs['input_ids'].shape[1]
    require(size + cfg['max_new_tokens'] <= cfg['context_tokens'], 'presupuesto de contexto excedido')
    return inputs, size


def generate(request, model_path, output):
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    cfg = request['generation']
    equal(cfg, GEN, 'generación')
    require(torch.cuda.is_available() and torch.cuda.device_count() == 1, 'CUDA única obligatoria')
    random.seed(cfg['seed'])
    torch.manual_seed(cfg['seed'])
    tokenizer = AutoTokenizer.from_pretrained(model_path, local_files_only=True, trust_remote_code=False)
    inputs, size = tokenize(tokenizer, request)  # Falla antes de cargar los pesos.
    torch.cuda.reset_peak_memory_stats()
    started = time.monotonic()
    model = AutoModelForCausalLM.from_pretrained(model_path, local_files_only=True, trust_remote_code=False,
                                              torch_dtype='auto', device_map='cuda')
    load_ms = (time.monotonic() - started) * 1000
    tokens = None
    try:
        require(model.device.type == 'cuda', 'modelo fuera de CUDA')
        model.eval()
        inputs = inputs.to(model.device)
        started = time.monotonic()
        with torch.inference_mode():
            tokens = model.generate(**inputs, **{k: cfg[k] for k in ('do_sample', 'max_new_tokens',
                'temperature', 'top_k', 'top_p', 'eos_token_id', 'pad_token_id')})
        completion = tokens[0, size:].tolist()
        reasoning = {tokenizer.convert_tokens_to_ids(tag) for tag in ('<think>', '</think>')}
        require(not reasoning.intersection(completion), 'tokens de razonamiento generados')
        text = tokenizer.decode(completion, skip_special_tokens=True).strip()
        inference_ms = (time.monotonic() - started) * 1000
        peak = torch.cuda.max_memory_allocated()
        require(peak <= RESOURCES['max_cuda_allocated_bytes'], 'pico CUDA por encima del presupuesto')
        require(text and len(text) <= 2400 and not text.startswith(('```', '{'))
                and '<think>' not in text and '</think>' not in text, 'salida FreeText inválida')
        write(output / 'qwen-e0.json', dict(contract_version='atlas-dialogue-freetext-en-v1',
              schema_version='1.0', stage='E0', session_id=request['session_id'], text=text,
              raw_output=text, text_sha256=digest(text.encode()), duration_ms=inference_ms,
              model=MODEL, **{k: request[k] for k in ('description_sha256', 'session_sha256',
                  'transcript_sha256', 'prompt_version', 'prompt_sha256')}))
        write(output / 'worker-telemetry.json', dict(load_ms=load_ms, inference_ms=inference_ms,
              peak_cuda_allocated_bytes=peak, input_tokens=size, model_loads=1, inferences=1))
    finally:
        del model, inputs, tokens
        torch.cuda.empty_cache()
        allocated = torch.cuda.memory_allocated()
        reserved = torch.cuda.memory_reserved()
        write(output / 'worker-release.json', dict(allocated_bytes=allocated, reserved_bytes=reserved))
        require(allocated == reserved == 0, 'memoria CUDA del worker no liberada')


if __name__ == '__main__':
    signal.signal(signal.SIGALRM, lambda *_: os._exit(124))
    signal.alarm(LIMITS['timeout_seconds'])  # Respaldo in-container; el host detiene y verifica Docker.
    os.umask(0o077)
    package, model, output = map(Path, ('/pilot', '/model', '/output'))
    for key in ('HF_HUB_OFFLINE', 'TRANSFORMERS_OFFLINE'):
        require(os.environ.get(key) == '1', 'modo offline ausente')
    request = validate(package, model, execute=True)
    write(output / 'worker-started.json', {'session_id': request['session_id'], 'stage': 'E0'})
    generate(request, model, output)
