"""Prepara y supervisa un solo perfil expandido E1, con autorización propia."""
import argparse
from copy import deepcopy
from io import BytesIO
from pathlib import Path
import signal
from tempfile import TemporaryDirectory
from uuid import uuid4

from PIL import Image
from research import dq_pilot56_host as host
from research.dq_pilot53_supervisor import VisualSupervisor
from research.dq_pilot_e1_multivisual import PROFILES, image_layout, multi_profile
from research.dq_pilot_gb10_runtime_v1 import concise_request_messages
from research.dq_pilot_stage_lease_v1 import StageLease
from scripts.check_dq_pilot53_processor import processor_check
from scripts.prepare_dq_pilot52_visual import digest, file_digest, materialize_native, native_bytes, publish, read, require
from scripts.prepare_dq_pilot53_worker import RUNTIME, prepare
from scripts.run_dq_cpu_resident import CPUPort, assets, plan_builder
from scripts.run_dq_flexible_concise import preflight, seal_expected

FILES = Path(__file__).resolve()
CAMPAIGN = FILES.parents[2]
CONTROL_ID = '11f916f2-3f65-4c5d-8254-fa4350fdd899'


def bound_assets(root):
    return dict(**assets(root), grouped_contract=host.ROOT/'research/dq_pilot_e1_multivisual.py',
                flexible_launch=FILES, flexible_processor=FILES.with_name('check_dq_pilot53_processor.py'),
                flexible_contract=host.ROOT/'research/dq_pilot_flexible_v1.py',
                flexible_projection=host.ROOT/'research/dq_pilot_supervised_visual_v1.py',
                question_stop=host.ROOT/'research/dq_pilot_question_stop.py',
                grouped_experiment=root/'experiment.json',
                grouped_preparer=FILES.with_name('prepare_dq_pilot53_worker.py'))


class GroupedPort(CPUPort):
    def extra_assets(self):
        return bound_assets(self.packet.parent)

    def postflight(self, identity):
        observed = super().postflight(identity)
        if observed['cgroup_state'] != 'empty' or not observed['process']['terminated']:
            return observed
        with self.lease._guard(reject_busy=True):
            require(read(self.lease.owner)['operation_sha256'] == self.plan['operation_sha256'],
                    'el cierre pertenece a otro permiso')
            unit = self._ours(identity)
            require(unit['MainPID'] == '0' and unit['SubState'] in ('exited','failed','dead'),
                    'la unidad todavía tiene un proceso principal')
            path = host.CGROUPS/identity['cgroup_path'].lstrip('/')
            require(path.name == identity['unit'], 'grupo distinto de la unidad propia')
            if path.exists():
                events = dict(line.split() for line in (path/'cgroup.events').read_text().splitlines())
                require(events['populated'] == '0' and not (path/'cgroup.procs').read_text().strip(),
                        'el grupo todavía contiene procesos')
                path.rmdir()
                publish(self.control/'owned-cgroup-cleanup.json', native_bytes(dict(identity=identity,
                        prior_events=events, state_after='removed')))
        return super().postflight(identity)


def get_case(root, stage, *, lease):
    expected = read(root/'expected.json')
    manifest = read(root/'packet/plan.pending.json')
    plan = manifest['plan']
    build = plan_builder(root)
    profile = root.name
    require(stage == expected['stage'] == 'E1' and multi_profile(expected['session_id']) == profile
            and plan['experimental_visual_inputs'] == len(image_layout(profile))
            and plan == build(expected, files=plan['files'], image_id=None), 'identidad multivisual divergente')
    worker = GroupedPort(plan=plan, packet=root/'packet', checkpoint=Path(read(root/'packet/host-target.json')['checkpoint']),
                        control=root/'dq56-control', output=root/'execution', fetch_expected=lambda:read(root/'expected.json'),
                        lease=lease)
    return expected, manifest, build, worker


def resized_jpeg(path, *, expected_sha, edge):
    payload = path.read_bytes()
    require(file_digest(payload) == expected_sha, 'original Mapillary divergente')
    with Image.open(BytesIO(payload)) as source, source.convert('RGB') as rgb:
        rgb.thumbnail((edge,edge), Image.Resampling.LANCZOS)
        output = BytesIO()
        rgb.save(output, 'JPEG', quality=95, subsampling=0)
        return output.getvalue()


def prepare_profile(profile, root, lease):
    runtime = lease.root.parent
    control = runtime/'dq-flex-es-concise-stop-01/E1'
    terminal = read(control/f'inbox/terminals/{CONTROL_ID}.json')
    require(terminal['operation_id'] == CONTROL_ID, 'terminal ajeno al control STOP')
    evidence = read(control/'analysis.json')
    require(evidence['terminal_status'] == terminal['status']
            and evidence['execution_verdict'] == 'SUCCEEDED' and evidence['structure']['status'] == 'PASS'
            and evidence['generation']['termination_reason'] == 'question_block_closed'
            and evidence['operation_sha256'] == terminal['operation_sha256']
            and evidence['release']['cgroup_state'] == 'removed'
            and evidence['release']['terminal_sha256'] == digest(terminal),
            'el control STOP requiere pregunta aceptada y cierre acreditado')
    if profile == 'C':
        b_plan = read(CAMPAIGN/'B/packet/plan.pending.json')['plan']
        b_terminal = read(CAMPAIGN/'B/inbox/terminals'/f"{b_plan['operation_id']}.json")
        require(b_terminal['status'] == 'SUCCEEDED' and b_terminal['operation_sha256'] == b_plan['operation_sha256'],
                'C requiere una ejecución B conforme')
    old_expected = read(control/'expected.json')
    require(terminal['operation_sha256'] == digest(old_expected), 'linaje del control STOP divergente')
    source_profiles = runtime/'dq-multivisual-profiles-e1-v1/profiles.json'
    source_audit = runtime/'dq-flex-multivisual-10x4-e1/audit.json'
    profile_set, audit = read(source_profiles), read(source_audit)
    measured = profile_set['profiles'][profile]
    require(profile_set['source_audit_sha256'] == file_digest(source_audit.read_bytes())
            and audit['ground_truth_used'] is False and profile_set['ground_truth_used'] is False,
            'auditoría multivisual divergente')
    photos = {photo['sha256']:photo for group in audit['candidates'] for photo in group['selected']}
    spec = PROFILES[profile]
    ranking, reserve = (read(control/f'packet/{key}.json') for key in ('ranking','reserve'))
    checkpoint = Path(read(control/'packet/host-target.json')['checkpoint'])
    host_runtime = host.runtime_receipt(host.PYTHON, RUNTIME)
    require(host_runtime == read(control/'packet/host-runtime.json'), 'runtime distinto del control STOP')

    expected = deepcopy(old_expected)
    operation = str(uuid4())
    session = f'dq-flex-es-stop-{profile.lower()}-{operation}'
    expected.update(operation_id=operation, session_id=session)
    inp, request = expected['input'], expected['input']['request']
    candidates, panel_images, request_images = [], [], []
    root.mkdir(mode=0o700)
    with TemporaryDirectory(dir=root) as temporary:
        scratch = Path(temporary)
        media = scratch/'media'
        media.mkdir()
        for rank, group in enumerate(measured['grouped_layout'], 1):
            alias = f'C{rank}'
            candidate_id = group['candidate_id']
            require(ranking['results'][rank-1]['candidate_id'] == candidate_id, 'candidato fuera del Top-10')
            candidates.append(dict(candidate_id=candidate_id, candidate_ref=alias, source_rank=rank))
            for image in group['images']:
                original_sha = image['source_sha256']
                photo = photos[original_sha]
                require(photo['ref'] == image['photo_ref'] and photo['ref'].startswith(group['candidate_ref']+'-'),
                        'la vista no pertenece a la celda declarada')
                source = runtime.parent/'data/cache/mapillary'/photo['logical_path']
                payload = resized_jpeg(source, expected_sha=original_sha, edge=spec['edge'])
                sha = file_digest(payload)
                publish(media/f'{sha}.jpg', payload)
                ref = f"I{image['image_index']}"
                row = dict(candidate_ref=alias, image_ref=ref, sha256=sha, size_bytes=len(payload))
                request_images.append(dict(**row, logical_path=f'media/{ref}.jpg'))
                panel_images.append(dict(**row, source_sha256=original_sha, image_id=photo['mapillary_id'],
                    photo_ref=photo['ref'], sequence=photo['sequence_id'], heading=photo['orientation_degrees'],
                    position_relation=photo['position_relation'], surface_distance_m=photo['surface_distance_m'],
                    association=photo['association'], attribution=photo['attribution']))
        require([(row['image_ref'],row['candidate_ref']) for row in request_images] == image_layout(profile)
                and len({row['source_sha256'] for row in panel_images}) == len(panel_images),
                'orden, cobertura o duplicados divergentes')
        panel = dict(contract_version='dq-e1-experimental-grouped-panel-v1', profile=profile,
                     source_ranking_sha256=inp['ranking_sha256'], ground_truth_used=False, round_index=1,
                     candidates=candidates, images=panel_images)
        panel_sha = digest(panel)
        inp.update(panel_sha256=panel_sha, panel_envelope_sha256=digest(dict(session_id=session, panel=panel)),
                   candidates_and_photos_sha256=digest(dict(candidates=candidates, images=panel_images)))
        grids = measured['image_grid_thw']
        request.update(session_id=session, images=request_images, source_panel_sha256=panel_sha,
            processor_expectation=dict(profile=f'dq-e1-multivisual-{profile}', preprocessing='rgb-convert-no-exif-transpose',
                input_tokens=measured['input_tokens'], image_grid_thw=grids, pixel_values_shape=measured['pixel_values_shape'],
                image_order=[row['image_ref'] for row in request_images]))
        native = concise_request_messages(request)
        request.update(native_messages=native.pop('messages'), native_prompt_identity=native)
        require(request['native_messages'][0] == old_expected['input']['request']['native_messages'][0]
                and request['history'] == old_expected['input']['request']['history']
                and request['generation'] == old_expected['input']['request']['generation'], 'contenido de control divergente')
        seal_expected(expected)
        temporary_request = materialize_native(expected, media=media, output=scratch/'native')
        report = processor_check(temporary_request, checkpoint, sha256=inp['request_sha256'], measure_input_tokens=True)
        expectation = report['expectation']
        visual = sum(t*h*w//4 for t,h,w in expectation['image_grid_thw'])
        limit = read(checkpoint/'config.json')['text_config']['max_position_embeddings']
        require(visual == spec['visual_tokens'] and expectation['input_tokens'] + request['generation']['max_new_tokens'] <= limit,
                'presupuesto fuera del perfil sellado')
        request['processor_expectation'] = expectation
        seal_expected(expected)

        publish(root/'expected.json', native_bytes(expected))
        publish(root/'cpu-policy.json', (control/'cpu-policy.json').read_bytes())
        publish(root/'experiment.json', native_bytes(dict(contract_version='dq-e1-multivisual-experiment-v1',
            profile=profile, status='PENDING_OPERATOR_AUTHORIZATION', parent_operation=CONTROL_ID,
            source_profiles_sha256=file_digest(source_profiles.read_bytes()), source_audit_sha256=file_digest(source_audit.read_bytes()),
            source_photos_unique=len(panel_images), camera_metadata_in_prompt=False, ground_truth_used=False)))
        context = dict(mode='real', stage='E1', session_id=session, ranking=ranking, reserve=reserve,
                       **{key:inp[key] for key in ('ranking_sha256','reserve_sha256','ct2l_terminal_sha256','accumulated_description_sha256')})
        return prepare(expected, context, panel, media=media, checkpoint=checkpoint, packet=root/'packet',
                       image_id=None, host_runtime=host_runtime, host_output=root/'execution',
                       extra_assets=bound_assets(root), plan_builder=plan_builder(root))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('prepare','preflight','run-authorized','reconcile'))
    parser.add_argument('--profile', required=True, choices=PROFILES)
    parser.add_argument('--authorization',type=Path)
    parser.add_argument('--approved-sha256')
    args = parser.parse_args()
    root = CAMPAIGN/args.profile
    lease = StageLease.for_host()
    if args.action == 'prepare':
        result = prepare_profile(args.profile, root, lease)
    elif args.action == 'preflight':
        result = preflight(root,'E1',lease=lease,case_loader=get_case,save=not (root/'preflight.cpu.json').exists())
    else:
        expected, manifest, build, worker = get_case(root,'E1',lease=lease)
        supervisor = VisualSupervisor(state=root/'state',inbox=root/'inbox',lease=lease,worker=worker)
        supervisor.build_plan = build
        if args.action == 'run-authorized':
            require(args.authorization and args.approved_sha256, 'autorización explícita requerida')
            proof = read(root/'preflight.cpu.json')['worker_validate_only']
            require(proof['plan_sha256'] == manifest['plan_sha256'] and proof['generate_calls'] == 0,
                    'preflight fuera de alcance')
            def cancel(_signal, _frame):
                if worker.control.is_dir():
                    (worker.control/'cancel.requested').touch()
            signal.signal(signal.SIGINT,cancel)
            signal.signal(signal.SIGTERM,cancel)
            result = supervisor.run(expected,manifest['plan'],output=worker.output,
                                    authorization=read(args.authorization),approved_sha256=args.approved_sha256)
        else:
            result = supervisor.reconcile(expected,output=worker.output)
    print(native_bytes(result).decode(),end='')


if __name__ == '__main__':
    main()
