"""Reproduce únicamente el preprocesado CPU oficial del H27 A0/R0 archivado."""
from __future__ import annotations

import argparse
from importlib.metadata import version
import json
import os
from pathlib import Path

from research.dq_pilot_e1_multivisual import ADAPTIVE, ADAPTIVE_PROCESSOR, request_image_layout
from research.dq_pilot_flexible_v1 import is_concise_request
from research.dq_pilot_gb10_runtime_v1 import concise_request_messages, load_and_validate_request
from research.dq_pilot_supervised_visual_v1 import file_digest, require
from research.dq_pilot_zero_shot_v1 import build_native_messages

REVISION = 'cf5c7b8a79ce055a83706fcbe0b94edf31b1cb40'
MODEL = 'graysonggg/dlgpr'
ARCHIVED_REQUEST = 'bc0552fc3c15262c82dd171706e1a30e3ae03415fbb6e382a92960c29ec18fad'
CHECKPOINT_MANIFEST = 'a966a6acdc2de262e58a2c8905c830fbd2f2cf54d2cb8b3ef13bcdae8a66f8b2'
AUXILIARY = {
    'config.json': 'cf9a1cfd3a1e30928894bd17e5e6e0f934067b1805388f152e7ea1025fd25a53',
    'generation_config.json': 'e188eaa07f2bbc9fc3d858ed7ce2fb7ba0a3dc584d2b31747d05d64a58cb44ef',
    'preprocessor_config.json': 'c1c9d43adb750cc52f317b130734fefa8edba78a5814066f6c10ecc1826e98af',
    'tokenizer_config.json': '8160131af9f1a4b44ace4fb7a707d6315f90efa6bcb4828a82972dfafed6a458',
    'chat_template.jinja': 'a0bc6f6fc7a29a80017a433e8f03a1cc1236e838a944a2d034295a60c4f2fddb',
    'model.safetensors.index.json': '4be35310ddc165e46e88de4c3fec8c1210014b0b8717f4544d82cc740814ae0c',
    'tokenizer.json': '9c5ae00e602b8860cbd784ba82a8aa14e8feecec692e7076590d014d7b7fdafa',
}


def check_checkpoint_files(checkpoint):
    manifest = (checkpoint/'atlas-checkpoint-manifest.json').read_bytes()
    identity = json.loads(manifest)
    require(file_digest(manifest) == CHECKPOINT_MANIFEST and (identity['model_id'], identity['revision']) == (MODEL, REVISION),
            'checkpoint oficial divergente')
    hashes = {name: file_digest((checkpoint/name).read_bytes()) for name in AUXILIARY}
    require(hashes == AUXILIARY, 'configuración auxiliar del checkpoint divergente')
    return hashes


def processor_check(request_path, checkpoint, *, sha256, measure_layout=False):
    require(os.environ.get('CUDA_VISIBLE_DEVICES') == '' and os.environ.get('HF_HUB_OFFLINE') == '1'
            and os.environ.get('TRANSFORMERS_OFFLINE') == '1', 'processor solo con CUDA invisible y modo offline')
    require(file_digest(request_path.read_bytes()) == sha256, 'solicitud divergente')
    request, observed_sha = load_and_validate_request(request_path)
    require(observed_sha == sha256, 'identidad de solicitud divergente')
    hashes = check_checkpoint_files(checkpoint)
    arguments = dict(image_refs=[row['image_ref'] for row in request['images']],
                     dialogue_history=request['history']['native_text'])
    regenerated = (concise_request_messages(request)
                   if is_concise_request(request) else build_native_messages(**arguments))
    require(request['native_messages'] == regenerated.pop('messages') and request['native_prompt_identity'] == regenerated,
            'prompt/historial nativo divergente')

    from PIL import Image
    from transformers import AutoProcessor

    processor = AutoProcessor.from_pretrained(checkpoint, local_files_only=True, trust_remote_code=False)
    require(processor.chat_template.rstrip() == (checkpoint/'chat_template.jinja').read_text().rstrip(), 'plantilla no oficial')
    images, order, messages = {}, [], []
    try:
        for row in request['images']:
            with Image.open(request_path.parent/row['logical_path']) as image:
                images[row['image_ref']] = image.convert('RGB')
        for message in request['native_messages']:
            if isinstance(message['content'], str):
                messages.append(message)
                continue
            content = []
            for item in message['content']:
                if item['type'] == 'image':
                    order.append(item['image_ref'])
                    content.append({'type':'image', 'image':images[item['image_ref']]})
                else:
                    content.append(item)
            messages.append({**message, 'content':content})
        inputs = processor.apply_chat_template(messages, tokenize=True, add_generation_prompt=True,
                                               return_dict=True, return_tensors='pt')
    finally:
        for image in images.values():
            image.close()
    require(all(value.device.type == 'cpu' for value in inputs.values()), 'tensores fuera de CPU')
    expected = request['processor_expectation']
    observed = dict(profile=expected['profile'], preprocessing='rgb-convert-no-exif-transpose', image_order=order,
                    input_tokens=int(inputs.input_ids.shape[1]), pixel_values_shape=list(inputs.pixel_values.shape),
                    image_grid_thw=inputs.image_grid_thw.tolist())
    if measure_layout:
        profile = ADAPTIVE_PROCESSOR if request.get('visual_profile') == ADAPTIVE else 'dq-development-profile-b'
        require(expected['profile'] == profile and expected['image_order'] == observed['image_order']
                and len(observed['image_grid_thw']) == len(request_image_layout(request)),
                'perfil de medición development divergente')
        expected = observed
    require(observed == expected, 'processor divergente de la expectativa congelada')
    return dict(request_sha256=sha256, model=MODEL, revision=REVISION, mode='historical_processor_cpu',
                processor=type(processor).__name__, tokenizer=type(processor.tokenizer).__name__, expectation=observed,
                generation=request['generation'], prompt_identity=regenerated, history_sha256=request['history']['sha256'],
                checkpoint_manifest_sha256=CHECKPOINT_MANIFEST, auxiliary_sha256=hashes,
                versions={package:version(package) for package in ('torch','transformers','tokenizers','pillow')},
                model_loaded=False, generate_calls=0, gpu_used=False)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--request', type=Path, required=True)
    parser.add_argument('--checkpoint', type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(processor_check(args.request, args.checkpoint, sha256=ARCHIVED_REQUEST), indent=2, sort_keys=True))
