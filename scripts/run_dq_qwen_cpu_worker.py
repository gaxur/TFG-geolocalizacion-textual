"""Qwen BF16 sin red ni aceleradores, una operación por proceso."""
import os
from pathlib import Path
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from research.dq_pilot_supervised_v1 import digest, digest_text
from research.dq_pilot_supervised_visual_v1 import project_translation
from scripts.dq_pilot32_e0_contract import GEN, MODEL, read, require, write
from scripts.run_dq_pilot32_qwen_e0_worker import tokenize


CPU_ENV = dict(CUDA_VISIBLE_DEVICES='', NVIDIA_VISIBLE_DEVICES='void',
               HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1')
GENERATION_KEYS = ('do_sample', 'max_new_tokens', 'temperature', 'top_k', 'top_p', 'eos_token_id', 'pad_token_id')


def guard_cpu(dev=Path('/dev')):
    require(all(os.environ.get(k) == v for k, v in CPU_ENV.items())
            and not any(p.name.startswith(('nvidia', 'dri', 'kfd', 'dxg')) for p in dev.iterdir()),
            'aislamiento CPU/offline no acreditado')


def generate(expected, model_path):
    guard_cpu()  # Antes de importar el runtime.
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    inp = expected['input']
    cfg = {**GEN}
    if expected['component'] == 'qwen_translation':
        cfg['max_new_tokens'] = inp['generation']['maximum_new_tokens']
    torch.random.default_generator.manual_seed(cfg['seed'])  # Solo el generador CPU.
    local = dict(local_files_only=True, trust_remote_code=False)
    tokenizer = AutoTokenizer.from_pretrained(model_path, **local)
    inputs, size = tokenize(tokenizer, dict(prompt=inp['prompt'], generation=cfg))
    require(all(t.device.type == 'cpu' for t in inputs.values()), 'entrada fuera de CPU')
    start = time.monotonic()
    model = AutoModelForCausalLM.from_pretrained(model_path, **local, dtype=torch.bfloat16, device_map='cpu')
    load_ms = (time.monotonic() - start) * 1000
    require(model.device.type == 'cpu' and all(p.device.type == 'cpu' for p in model.buffers())
            and all(p.device.type == 'cpu' and (not p.is_floating_point() or p.dtype == torch.bfloat16)
                    for p in model.parameters()), 'modelo fuera del perfil CPU BF16')
    model.eval()
    start = time.monotonic()
    with torch.inference_mode():
        tokens = model.generate(**inputs, **{k: cfg[k] for k in GENERATION_KEYS})
    require(tokens.device.type == 'cpu', 'salida fuera de CPU')
    completion = tokens[0, size:].tolist()
    require(not {tokenizer.convert_tokens_to_ids(tag) for tag in ('<think>', '</think>')}.intersection(completion),
            'tokens de razonamiento generados')
    text = tokenizer.decode(completion, skip_special_tokens=True).strip()
    duration = (time.monotonic() - start) * 1000
    require(text and len(text) <= 2400 and not text.startswith(('```', '{')) and '<' not in text and '>' not in text,
            'salida Qwen inválida')
    del model, inputs, tokens  # La terminación/cgroup se comprueban desde el host.
    if expected['component'] == 'qwen':
        result = dict(contract_version='atlas-dialogue-freetext-en-v1', schema_version='1.0', stage=expected['stage'],
                      session_id=expected['session_id'], text=text, raw_output=text, text_sha256=digest_text(text),
                      duration_ms=duration, model=MODEL, prompt_version=MODEL['prompt_version'],
                      **{k: inp[k] for k in ('description_sha256', 'session_sha256', 'transcript_sha256', 'prompt_sha256')})
    else:
        result = project_translation(expected, dict(schema_version='1.0', contract_version='dq-pilot-translation-result-v1',
            status='translated_pending_human_review', round_index=int(expected['stage'][1:]),
            **{k: inp[k] for k in ('source_language', 'target_language', 'source_question', 'source_question_sha256', 'translator')},
            translated_question=text, translated_question_sha256=digest_text(text), semantic_repair_performed=False,
            automatic_retries=0, fallback_used=False, network_used=False, validation=dict(structural='passed',
                semantic='pending_human_review', source_question_preserved=True, human_review_required=True)))
    return result, dict(device='cpu', dtype='bfloat16', model_loads=1, inferences=1, load_ms=load_ms,
                        inference_ms=duration, input_tokens=size, result_sha256=digest(result))


def run(directory, model_path, operation_sha):
    from research.dq_supervised_qwen_cpu import check_expected

    expected = read(directory/'expected.json')
    check_expected(expected)
    require(digest(expected) == operation_sha == read(directory/'armed')['operation_sha256']
            and not (directory/'result.json').exists(), 'worker Qwen CPU no armado para esta operación')
    result, evidence = generate(expected, model_path)
    write(directory/'result.json', dict(operation_sha256=operation_sha, result=result))
    write(directory/'worker-cpu.json', dict(operation_sha256=operation_sha, **evidence))


if __name__ == '__main__':
    os.umask(0o077)
    run(Path('/run-output'), Path('/model'), sys.argv[1])
