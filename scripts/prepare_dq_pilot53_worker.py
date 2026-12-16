"""Prepara un paquete visual privado y no autorizado para el worker DQ17."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from research.dq_pilot53_supervisor import launch_plan
from research.dq_pilot_e1_multivisual import ADAPTIVE, image_layout, request_image_layout
from research.dq_pilot_gb10_runtime_v1 import AUTHORIZATION_CONTRACT_V2, GENERATION, validate_authorization
from research.dq_pilot_runtime_manifest_v2 import load_runtime_manifest
from research.dq_pilot_supervised_visual_v1 import digest, file_digest, native_bytes, require
from scripts.check_dq_pilot53_processor import processor_check
from scripts.prepare_dq_pilot52_visual import materialize_native, publish, read
from scripts.run_dq_pilot17_generic_worker import DIRECT_H27

ROOT = Path(__file__).resolve().parents[1]
RUNTIME = ROOT/'config/dq_pilot14_gb10_runtime.json'
WORKER = ROOT/'scripts/run_dq_pilot17_generic_worker.py'
SCHEMA = ROOT/'schemas/dq_pilot_host_outcome_v1.schema.json'


def pending_native_documents(plan, report, *, manifest_sha256, checkpoint_path, output_path, prior_sha256):
    files = plan['files']
    identities = dict(request_sha256=plan['request_sha256'], runtime_sha256=files['runtime'],
        runtime_implementation_sha256=files['runtime_implementation'], checkpoint_manifest_sha256=report['checkpoint_manifest_sha256'],
        worker_sha256=files['worker'], execution_supervisor_sha256=files['supervisor'], panel_artifact_sha256=files['panel'],
        ranking_artifact_sha256=files['ranking'], configuration_sha256=plan['configuration_sha256'], preflight_sha256=files['processor'],
        source_panel_sha256=plan['panel_sha256'], source_ranking_sha256=plan['ranking_sha256'], output_root=output_path,
        normalized_runtime_sha256=files['normalized_runtime'], checkpoint_root=checkpoint_path,
        checkpoint_auxiliary_sha256={k:v for k,v in report['auxiliary_sha256'].items() if k != 'tokenizer.json'},
        panel_ranking_lineage_sha256=files['lineage'], source_package_manifest_sha256=manifest_sha256,
        failed_run_manifest_sha256=prior_sha256, mode='one_shot')
    image_count = plan.get('experimental_visual_inputs', 4)
    adaptive = plan.get('visual_profile') == ADAPTIVE
    ats_sequential = adaptive and plan.get('execution_variant') == 'gb10_ats_sequential'
    auth = dict(schema_version='1.0', contract_version=AUTHORIZATION_CONTRACT_V2, **identities,
                status='PENDING_OPERATOR_AUTHORIZATION', approved=False, gpu_authorized=False, authorization_consumed=False,
                maximum_model_loads=1, maximum_generate_calls=1, queries=1, images=image_count, generation=GENERATION,
                network_permitted=False, downloads_permitted=False, training_permitted=False, ground_truth_permitted=False,
                retain_private_output=True, automatic_retries=0, fallbacks=0, one_shot=True, reusable=False)
    validate_authorization(auth, **identities, require_approved=False, image_count=image_count,
                           cpu_only=image_count != 4 and not ats_sequential, adaptive_visual=adaptive,
                           ats_sequential=ats_sequential)
    envelope = dict(schema_version='1.0', contract_version='dq-pilot17-launch-envelope-v1',
        authorization_sha256=file_digest(native_bytes(auth)), request_sha256=plan['request_sha256'],
        worker_sha256=files['worker'], supervisor_sha256=files['supervisor'], output_root=output_path, one_shot=True)
    return auth, envelope


def prepare(expected, context, panel, *, media, checkpoint, packet, image_id, host_runtime=None, host_output=None,
            extra_assets=None, weight_load_variant=None, plan_builder=launch_plan):
    inp = expected['input']
    require(expected['mode'] == context['mode'] == 'real' and all(expected[k] == context[k] for k in ('session_id','stage'))
            and all(inp[k] == context[k] for k in ('ranking_sha256','reserve_sha256','ct2l_terminal_sha256','accumulated_description_sha256'))
            and digest(panel) == inp['panel_sha256'] and panel['source_ranking_sha256'] == inp['ranking_sha256']
            and panel['ground_truth_used'] is False and panel['round_index'] == int(expected['stage'][1:]),
            'panel o contexto de otra operación')
    ranking, reserve = context['ranking'], context['reserve']
    count = 253
    results = ranking['results']
    if 'catalog_identity' in ranking:
        require(ranking['gallery_id'] == 'madrid-centro-retiro-50m' and ranking['candidate_count'] == 1671
                and ranking['exhaustive'] is True and ranking['ground_truth_used'] is False
                and ranking['reserve_top50'] == [row['candidate_id'] for row in results[:50]],
                'identidad de catálogo conjunto divergente')
        count = 1671
    require(len(results) == len({row['candidate_id'] for row in results}) == count
            and reserve['results'] == results[:20]
            and all(digest(doc) == inp[key] for key, doc in (
                ('ranking_sha256', ranking), ('reserve_sha256', reserve))), 'ranking/reserva completos divergentes')
    candidates = {candidate['candidate_ref']: candidate for candidate in panel['candidates']}
    image_candidates = {image['candidate_ref'] for image in panel['images']}
    require(len(candidates) == len(panel['candidates']), 'candidatos duplicados')
    request = inp['request']
    if request.get('visual_profile') == ADAPTIVE:
        layout = request_image_layout(request)
        require(panel.get('visual_profile') == ADAPTIVE
                and list(candidates) == [ref for _, ref in image_layout('DEV')]
                and [(image['image_ref'], image['candidate_ref']) for image in panel['images']] == layout,
                'cobertura adaptativa divergente del panel')
        for rank, (ref, candidate) in enumerate(candidates.items(), 1):
            covered = ref in image_candidates
            require(candidate['source_rank'] == rank and candidate['candidate_id'] == results[rank-1]['candidate_id']
                    and candidate['visual_status'] == ('available' if covered else 'unavailable')
                    and candidate['image_ref'] == (f'I{rank}' if covered else None)
                    and candidate['missing_reason'] == (None if covered else 'NO_ELIGIBLE_LOCAL_IMAGE'),
                    'candidato adaptativo divergente del ranking')
        panel_candidates = [candidates[image['candidate_ref']] for image in panel['images']]
    else:
        panel_candidates = panel['candidates']
    for candidate, image, row in zip(panel_candidates, panel['images'], request['images'], strict=True):
        rank = candidate['source_rank']
        require(1 <= rank <= 20 and reserve['results'][rank-1]['candidate_id'] == candidate['candidate_id']
                and (row['image_ref'], row['sha256'], row['size_bytes'], row['candidate_ref']) ==
                    (image['image_ref'], image['sha256'], image['size_bytes'], candidate['candidate_ref'])
                and image['candidate_ref'] == candidate['candidate_ref'], 'Mapillary no corresponde a la reserva vigente')
    require(file_digest(RUNTIME.read_bytes()) == expected['configuration_sha256'], 'runtime no coincide con FastAPI')
    runtime = load_runtime_manifest(RUNTIME).document()
    request_path = materialize_native(expected, media=media, output=packet)
    report = processor_check(request_path, checkpoint, sha256=inp['request_sha256'])
    files = dict(runtime=RUNTIME.read_bytes(), worker=WORKER.read_bytes(),
                 runtime_implementation=(ROOT/'research/dq_pilot_gb10_runtime_v1.py').read_bytes(),
                 supervisor=(ROOT/'research/dq_pilot53_supervisor.py').read_bytes(), outcome_schema=SCHEMA.read_bytes(),
                 request=request_path.read_bytes(), normalized_runtime=native_bytes(runtime), panel=native_bytes(panel),
                 ranking=native_bytes(ranking), reserve=native_bytes(reserve), processor=native_bytes(report),
                 lineage=native_bytes({k:inp[k] for k in ('ct2l_terminal_sha256','ranking_sha256','reserve_sha256',
                    'panel_sha256','candidates_and_photos_sha256','accumulated_description_sha256')}))
    prior = dict(contract_version='atlas-dq53-prior-run-v1', operation_sha256=digest(expected),
                 status='NO_PRIOR_RUN_DECLARED_FOR_THIS_PENDING_PACKET', approved=False)
    if weight_load_variant is not None:
        require(weight_load_variant == DIRECT_H27 and image_id is None and expected['stage'] == 'E0'
                and 'diagnostic_launcher' in (extra_assets or {}), 'variante de carga fuera de Q1 diagnóstica')
        prior['weight_load_variant'] = weight_load_variant
    if image_id is None:
        from research.dq_pilot56_host import HOST_CODE
        from research.dq_pilot56_isolation import CODE as ISOLATION_CODE
        from research.dq_pilot_stage_lease_v1 import LEASE_CODE
        require(host_runtime is not None and host_output is not None and host_output.parent.is_dir()
                and not host_output.exists() and checkpoint == Path(runtime['model']['checkpoint_root']), 'rutas/runtime host no preparados')
        files.update(host_runtime=native_bytes(host_runtime), host_adapter=HOST_CODE.read_bytes(),
                     host_isolation=ISOLATION_CODE.read_bytes(), prior=native_bytes(prior),
                     stage_lease=LEASE_CODE.read_bytes(),
                     host_target=native_bytes(dict(packet=str(packet), checkpoint=str(checkpoint), output=str(host_output))))
        for name in ('host_runtime','host_target'):
            publish(packet/f'{name.replace("_", "-")}.json', files[name])
    if extra_assets:
        require(image_id is None and not files.keys() & extra_assets.keys(), 'activos adicionales fuera del plan host')
        files.update({key: path.read_bytes() for key, path in extra_assets.items()})
    plan = plan_builder(expected, files={k:file_digest(blob) for k, blob in files.items()}, image_id=image_id)
    for key in ('runtime','normalized_runtime','panel','ranking','reserve','processor','lineage'):
        publish(packet/f'{key.replace("_", "-")}.json', files[key])
    manifest = dict(plan=plan, plan_sha256=digest(plan), approved=False, gpu_authorized=False)
    publish(packet/'plan.pending.json', native_bytes(manifest))
    publish(packet/'prior-run.json', native_bytes(prior))
    if image_id is None:
        return manifest  # No se crea autorización ni launch-envelope al preparar el host.
    auth, envelope = pending_native_documents(plan, report, manifest_sha256=file_digest(native_bytes(manifest)),
        checkpoint_path='/dq-checkpoint', output_path='/dq-output/operation', prior_sha256=file_digest(native_bytes(prior)))
    for name, doc in (('authorization', auth), ('launch-envelope', envelope)):
        publish(packet/f'{name}.json', native_bytes(doc))
    return manifest


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ('expected','context','panel','media','checkpoint','packet'):
        parser.add_argument('--'+field, type=Path, required=True)
    parser.add_argument('--image-id', required=True)
    args = parser.parse_args()
    print(json.dumps(prepare(read(args.expected), read(args.context), read(args.panel), media=args.media,
                             checkpoint=args.checkpoint, packet=args.packet, image_id=args.image_id), indent=2))
