"""Sella cinco presentaciones visuales de E1 mediante el processor, solo offline."""
from __future__ import annotations

import argparse
from hashlib import sha256
from itertools import groupby
from math import prod
import os
from pathlib import Path

from research.dq_pilot_generation_transaction_v1 import sha_file
from research.dq_pilot_gb10_runtime_v1 import load_and_validate_request
from research.dq_pilot_stage_lease_v1 import StageLease
from scripts.audit_dq_multivisual_10x4 import variant_messages
from scripts.check_dq_pilot53_processor import check_checkpoint_files, processor_check
from scripts.prepare_dq_gb10_qualification import REQUEST_SHA
from scripts.prepare_dq_pilot52_visual import digest, native_bytes, publish, read, require

AUDIT_SHA = 'cb40f7061469f3fc05184131d45d30d566d11562a11c3c54f608943546713d6b'
PROFILES = {
    'B':('one_per_candidate_560', dict(edge=560, limit=1)),
    'C':('edge_448', dict(edge=448)),
    'D':('mosaic_672', dict(mosaic=True)),
    'E':('native_cache', {}),
}


def load_groups(audit, cache):
    groups, ids, hashes = [], set(), set()
    for index, candidate in enumerate(audit['candidates'], 1):
        alias = f'C{index:02}'
        require(candidate['candidate_ref'] == alias and candidate['rank'] == index, 'orden candidato divergente')
        files = []
        max_photos = 3 if index == 10 else 4
        require(len(candidate['selected']) == max_photos, 'cobertura archivada divergente')
        for slot, photo in enumerate(candidate['selected'], 1):
            path = (cache/photo['logical_path']).resolve(strict=True)
            require(path.is_relative_to(cache) and path.is_file()
                    and photo['ref'] == f'{alias}-F{slot}' and photo['mapillary_id'] not in ids
                    and photo['sha256'] not in hashes and sha_file(path) == photo['sha256'], 'foto divergente o repetida')
            files.append(dict(asset=dict(path=path)))
            ids.add(photo['mapillary_id'])
            hashes.add(photo['sha256'])
        groups.append(files)
    require(len(groups) == 10 and len(hashes) == 39, 'Top-10 archivado divergente')
    return groups


def layout(candidates, offsets, settings):
    out, offset = [], 0
    for candidate in candidates:
        photos = candidate['selected'][:settings.get('limit', 4)]
        count = 1 if settings.get('mosaic') else len(photos)
        order = list(range(offset, offset+count))
        groups = ([dict(image_index=order[0]+1, tiles_row_major=[p['ref'] for p in photos],
                        tile_source_sha256=[p['sha256'] for p in photos], visual_tokens=offsets[order[0]])]
                  if settings.get('mosaic') else
                  [dict(image_index=i+1, photo_ref=p['ref'], source_sha256=p['sha256'], visual_tokens=offsets[i])
                   for i,p in zip(order,photos,strict=True)])
        out.append(dict(candidate_ref=candidate['candidate_ref'], candidate_id=candidate['candidate_id'], images=groups))
        offset += count
    require(offset == len(offsets), 'grupos no consumen todas las imágenes')
    return out


def pixel_sha(tensor):
    require(tensor.device.type == 'cpu' and tensor.is_contiguous(), 'tensores fuera de CPU o no contiguos')
    return sha256(memoryview(tensor.detach().numpy()).cast('B')).hexdigest()


def build_profile(processor, groups, history, candidates, old, settings):
    messages, images = variant_messages(groups, history, **settings)
    try:
        batch = processor.apply_chat_template(messages, tokenize=True, add_generation_prompt=True,
                                              return_dict=True, return_tensors='pt')
        image_pad = processor.tokenizer.convert_tokens_to_ids('<|image_pad|>')
        input_ids = batch.input_ids[0].tolist()
        runs = [sum(1 for _ in group) for is_pad, group in groupby(input_ids, lambda value:value == image_pad) if is_pad]
        grids = batch.image_grid_thw.tolist()
        merge = processor.image_processor.merge_size
        by_view = [prod(grid)//merge**2 for grid in grids]
        require(len(images)==len(by_view) and runs==by_view==old['visual_tokens_per_image']
                and grids==old['image_grid_thw'] and sum(by_view)==old['visual_tokens']
                and len(input_ids)==old['input_tokens'], 'entrada visual divergente del inventario fijado')
        return dict(
            preflight='PASS_PROCESSOR_CPU', input_tokens=len(input_ids), visual_tokens=sum(by_view),
            image_grid_thw=grids, image_count=len(grids), grouped_layout=layout(candidates, by_view, settings),
            settings=settings, input_ids_sha256=digest(input_ids), pixel_values_sha256=pixel_sha(batch.pixel_values),
            pixel_values_shape=list(batch.pixel_values.shape), authorized=False, runnable=False,
        )
    finally:
        for view in images:
            view.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    require(os.environ.get('CUDA_VISIBLE_DEVICES') == '' and os.environ.get('HF_HUB_OFFLINE') == '1'
            and os.environ.get('TRANSFORMERS_OFFLINE') == '1', 'solo CPU y modo offline')
    host = StageLease.for_host().root.parent
    packet = host/'dq-flexible-concise-01/E1/packet'
    request, request_sha = load_and_validate_request(packet/'request.json')
    panel = read(packet/'panel.json')
    require(request_sha == REQUEST_SHA and digest(panel) == request['source_panel_sha256'], 'control E1 divergente')
    checkpoint = Path(read(packet/'host-target.json')['checkpoint'])
    check_checkpoint_files(checkpoint)
    source = host/'dq-flex-multivisual-10x4-e1/audit.json'
    require(sha_file(source) == AUDIT_SHA, 'inventario no congelado')
    audit = read(source)
    require(audit['ground_truth_used'] is False and audit['source_ranking_sha256'] == request['source_ranking_sha256']
            and audit['history_sha256'] == request['history']['sha256'], 'ranking o contexto E1 divergente')
    cache = (host.parent/'data/cache/mapillary').resolve(strict=True)
    groups = load_groups(audit, cache)
    control = processor_check(packet/'request.json', checkpoint, sha256=request_sha)
    control_grid = control['expectation']['image_grid_thw']
    from transformers import AutoProcessor
    processor = AutoProcessor.from_pretrained(checkpoint, local_files_only=True, trust_remote_code=False)
    merge = processor.image_processor.merge_size
    control_lengths = [prod(grid)//merge**2 for grid in control_grid]
    profiles = dict(A=dict(preflight='PASS_PROCESSOR_CPU', authorized=False, runnable=False, request_sha256=request_sha,
                           input_tokens=control['expectation']['input_tokens'], visual_tokens=sum(control_lengths),
                           image_count=4, image_grid_thw=control_grid,
                           grouped_layout=[dict(candidate_ref=c['candidate_ref'], candidate_id=c['candidate_id'],
                                                images=[dict(image_index=i, photo_ref=r['image_ref'], source_sha256=r['sha256'],
                                                             visual_tokens=visual)])
                                           for i,(c,r,visual) in enumerate(zip(panel['candidates'],request['images'],
                                                                               control_lengths,strict=True),1)]))
    for label,(baseline,settings) in PROFILES.items():
        profiles[label] = build_profile(processor, groups, request['history']['native_text'],
                                        audit['candidates'], audit['processor_measured'][baseline], settings)
    require(all(p['input_tokens']+1024 <= audit['text_context_limit'] for p in profiles.values()), 'contexto excedido')
    import torch
    require(not torch.cuda.is_initialized(), 'CUDA inesperada en el preflight visual')
    record = dict(contract='dq-multivisual-e1-profile-set-v1', source_audit_sha256=AUDIT_SHA, request_e1_sha256=request_sha,
                  history_sha256=request['history']['sha256'], ranking_sha256=request['source_ranking_sha256'],
                  official_checkpoint_revision=audit['checkpoint_revision'], max_rounds=3, max_new_tokens=1024,
                  inference_calls=0, weights_loaded=False, ground_truth_used=False, profiles=profiles)
    args.output.mkdir(mode=0o700)
    path = args.output/'profiles.json'
    publish(path, native_bytes(record))
    print(sha_file(path))
    for label,profile in profiles.items():
        print(label,profile['image_count'],profile['visual_tokens'],profile['input_tokens'],digest(profile))


if __name__ == '__main__':
    main()
