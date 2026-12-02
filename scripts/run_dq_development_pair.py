"""Sella y supervisa únicamente la primera generación de cada brazo E0."""
import argparse
from copy import deepcopy
from pathlib import Path
import signal
from tempfile import TemporaryDirectory
from uuid import uuid4

from research import dq_pilot56_host as host
from research.dq_pilot53_supervisor import VisualSupervisor
from research.dq_pilot_development_batch import development_arm
from research.dq_pilot_gb10_runtime_v1 import concise_request_messages
from research.dq_pilot_real_adapters_v1 import native_round_request
from research.dq_pilot_stage_lease_v1 import StageLease
from scripts.check_dq_pilot53_processor import processor_check
from scripts.prepare_dq_pilot52_visual import digest, file_digest, materialize_native, native_bytes, publish, read, require
from scripts.prepare_dq_pilot53_worker import RUNTIME, prepare
from scripts.run_dq_cpu_resident import plan_builder
from scripts.run_dq_e1_multivisual import GroupedPort, bound_assets as grouped_assets, resized_jpeg
from scripts.run_dq_flexible_concise import preflight, seal_expected

CODE = Path(__file__).resolve()
CAMPAIGN = CODE.parents[2]
ARMS = ('flexible','batch')


def bound_assets(root):
    return dict(**grouped_assets(root), comparison_launcher=CODE,
                batch_contract=host.ROOT/'research/dq_pilot_development_batch.py')


class DevelopmentPort(GroupedPort):
    def extra_assets(self):
        return bound_assets(self.packet.parent)


def get_case(root, stage, *, lease):
    expected = read(root/'expected.json')
    manifest = read(root/'packet/plan.pending.json')
    plan = manifest['plan']
    build = plan_builder(root)
    require(stage==expected['stage']=='E0' and development_arm(expected['session_id'])==root.name and
            plan['experimental_visual_inputs']==10 and plan==build(expected,files=plan['files'],image_id=None),
            'identidad de comparación divergente')
    worker = DevelopmentPort(plan=plan, packet=root/'packet', checkpoint=Path(read(root/'packet/host-target.json')['checkpoint']),
        control=root/'dq56-control', output=root/'execution', fetch_expected=lambda:read(root/'expected.json'), lease=lease)
    return expected,manifest,build,worker


def prepare_pair(lease):
    ref = lease.root.parent/'dq-flex-es-stop-multivisual/B'
    project = lease.root.parent.parent
    source = read(CAMPAIGN/'e0.selection.json')
    ranking = source['ranking']
    ranking_path = Path(source['ranking_source'])
    rankings_manifest = read(Path('/tmp/opencode/dq-dev620-v7-cohort-v1/rankings-manifest.json'))
    ranking_record = next(row for row in rankings_manifest['records'] if row['query_id']==source['query_id'])
    supervisor_path = ranking_path.with_name('supervisor.json')
    ranking_sha = file_digest(ranking_path.read_bytes())
    supervisor_sha = file_digest(supervisor_path.read_bytes())
    require(ranking_sha == ranking_record['ranking_sha256'] == source['ranking_sha256'] and read(ranking_path)==ranking
            and supervisor_sha==ranking_record['supervisor_sha256'] and source['ground_truth_used'] is False
            and not any(ranking['protocol'][key] for key in ('ground_truth_used','references_used','h38_h61_used')),
            'linaje de E0 divergente')
    require(tuple(row['candidate_id'] for row in source['selected'])==tuple(row['candidate_id'] for row in ranking['results'][:10]),
            'fotos ajenas al Top-10')
    reference = read(ref/'expected.json')
    checkpoint = Path(read(ref/'packet/host-target.json')['checkpoint'])
    runtime = host.runtime_receipt(host.PYTHON,RUNTIME)
    require(runtime==read(ref/'packet/host-runtime.json'),'runtime divergente')
    ranking_digest = digest(ranking)
    reserve = dict(contract_version='dq-development-reserve-v1',step='E0',round_index=0,top_n=20,
                   source_ranking_sha256=ranking_digest,results=ranking['results'][:20])
    desc = source['description']
    require(file_digest(desc.encode())==source['description_sha256'],'descripción divergente')
    shared = {}
    with TemporaryDirectory(dir=CAMPAIGN) as temp:
        scratch=Path(temp)
        media=scratch/'media'
        media.mkdir()
        candidates, public_media, rows = [],[],[]
        for rank,photo in enumerate(source['selected'],1):
            blob=resized_jpeg(project/photo['path'],expected_sha=photo['source_sha256'],edge=560)
            identity=file_digest(blob)
            publish(media/f'{identity}.jpg',blob)
            candidate,ref_id=f'C{rank}',f'I{rank}'
            candidates.append(dict(candidate_ref=candidate,candidate_id=photo['candidate_id'],source_rank=rank))
            base=dict(candidate_ref=candidate,image_ref=ref_id,sha256=identity,size_bytes=len(blob))
            public_media.append(dict(**base,logical_path=f'media/{ref_id}.jpg'))
            rows.append(dict(**base,source_sha256=photo['source_sha256'],image_id=photo['image_id'],
                association=photo['association'],sequence_id=photo['sequence_id'],
                surface_distance_m=photo['surface_distance_m']))
        require(len({row['sha256'] for row in rows})==10,'derivados repetidos')
        panel=dict(contract_version='dq-development-profile-b-panel-v1',round_index=0,ground_truth_used=False,
            source_ranking_sha256=ranking_digest,candidates=candidates,images=rows)
        panel_sha=digest(panel)
        shared.update(query_id=source['query_id'], panel_sha256=panel_sha, ranking_sha256=ranking_digest,
                      description_sha256=source['description_sha256'],operations={})
        for arm in ARMS:
            root=CAMPAIGN/arm
            root.mkdir(mode=0o700)
            expected=deepcopy(reference)
            operation=str(uuid4())
            session=f'dq-dev-b-{arm}-{operation}'
            expected.update(operation_id=operation,session_id=session,stage='E0')
            request=native_round_request(session_id=session,query_id=f"{source['query_id']}-E0",
                round_index=0,panel=panel,blind_images=public_media,original_description=desc,dialogue_history=[],
                expectation=dict(profile='dq-development-profile-b',preprocessing='rgb-convert-no-exif-transpose',
                    input_tokens=0,image_grid_thw=[],pixel_values_shape=[],image_order=[r['image_ref'] for r in rows]))
            native=concise_request_messages(request)
            request.update(native_messages=native.pop('messages'),native_prompt_identity=native)
            inp=dict(description_sha256=source['description_sha256'],accumulated_description_sha256=source['description_sha256'],
                candidates_and_photos_sha256=digest(dict(candidates=candidates,images=rows)),
                ct2l_terminal_sha256=supervisor_sha,panel_envelope_sha256=digest(dict(session_id=session,panel=panel)),
                panel_sha256=panel_sha,ranking_sha256=ranking_digest,reserve_sha256=digest(reserve),request=request)
            expected['input']=inp
            seal_expected(expected)
            path=materialize_native(expected,media=media,output=scratch/arm)
            report=processor_check(path,checkpoint,sha256=inp['request_sha256'],measure_layout=True)
            request['processor_expectation']=report['expectation']
            maximum=read(checkpoint/'config.json')['text_config']['max_position_embeddings']
            require(report['expectation']['input_tokens']+request['generation']['max_new_tokens']<=maximum,'contexto excesivo')
            seal_expected(expected)
            publish(root/'expected.json',native_bytes(expected))
            publish(root/'cpu-policy.json',(ref/'cpu-policy.json').read_bytes())
            publish(root/'experiment.json',native_bytes(dict(arm=arm,query_id=source['query_id'],ground_truth_used=False,
                    ranking_file_sha256=ranking_sha,selection_sha256=file_digest((CAMPAIGN/'e0.selection.json').read_bytes()))))
            context=dict(mode='real',stage='E0',session_id=session,ranking=ranking,reserve=reserve,
                **{key:inp[key] for key in ('ranking_sha256','reserve_sha256','ct2l_terminal_sha256','accumulated_description_sha256')})
            prepared=prepare(expected,context,panel,media=media,checkpoint=checkpoint,packet=root/'packet',image_id=None,
                            host_runtime=runtime,host_output=root/'execution',extra_assets=bound_assets(root),plan_builder=plan_builder(root))
            shared['operations'][arm]=dict(uuid=operation,plan_sha256=prepared['plan_sha256'],
                operation_sha256=prepared['plan']['operation_sha256'],processor_expectation=report['expectation'])
    publish(CAMPAIGN/'pair.json',native_bytes(shared))
    return shared


def main():
    args=argparse.ArgumentParser(description=__doc__)
    args.add_argument('action',choices=('prepare','preflight','run-authorized','reconcile'))
    args.add_argument('--arm',choices=ARMS)
    args.add_argument('--authorization',type=Path)
    args.add_argument('--approved-sha256')
    a=args.parse_args()
    lease=StageLease.for_host()
    if a.action=='prepare':
        result=prepare_pair(lease)
    else:
        require(a.arm in ARMS,'especificar brazo')
        root=CAMPAIGN/a.arm
        if a.action=='preflight':
            result=preflight(root,'E0',lease=lease,case_loader=get_case,save=not (root/'preflight.cpu.json').exists())
        else:
            expected, manifest, build, worker=get_case(root,'E0',lease=lease)
            supervisor=VisualSupervisor(state=root/'state',inbox=root/'inbox',lease=lease,worker=worker)
            supervisor.build_plan=build
            if a.action=='run-authorized':
                require(a.authorization and a.approved_sha256,'autorización propia por brazo requerida')
                proof=read(root/'preflight.cpu.json')['worker_validate_only']
                require(proof['plan_sha256']==manifest['plan_sha256'] and proof['generate_calls']==0,
                        'preflight fuera del plan')
                def cancel(_signal,_frame):
                    if worker.control.is_dir():
                        (worker.control/'cancel.requested').touch()
                signal.signal(signal.SIGINT,cancel)
                signal.signal(signal.SIGTERM,cancel)
                result=supervisor.run(expected,manifest['plan'],output=worker.output,
                                      authorization=read(a.authorization),approved_sha256=a.approved_sha256)
            else:
                result=supervisor.reconcile(expected,output=worker.output)
    print(native_bytes(result).decode(),end='')


if __name__=='__main__':
    main()
