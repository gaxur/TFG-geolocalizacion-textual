"""Smoke privado H11: V4 real con el ciclo one-shot DQ53 y sin FastAPI."""
import argparse
import hashlib
import os
from pathlib import Path
from uuid import uuid4

from research import dq_pilot56_host as host
from research import dq_supervised_ct2l as docker
from research.dq_pilot53_supervisor import POLICY_SHA256, VisualSupervisor, _owned
from research.dq_pilot_stage_lease_v1 import LEASE_CODE, StageLease
from research.dq_pilot_supervised_visual_v1 import HEX_RE, digest, native_bytes, require
from scripts.prepare_dq_pilot52_visual import publish, read
from scripts.run_visual_fixture_v4 import MODEL_FILES
from src.tfg_phase0.final_visual_ranking import MODEL, final_visual_ranking, visual_request
from src.tfg_phase0.final_visual_v4 import evidence_from_v4, prepare_v4

ROOT = host.ROOT
IMAGE = 'sha256:e19d2217e9012df4dac5a28a2b818634ffac2649fc8c66878df060e8aeb01e88'
TIMEOUT = 240
RUNNER = ROOT/'scripts/run_visual_fixture_v4.py'


def seal_files(packet, model):
    require(all(p.is_absolute() and p == p.resolve() and not any(c in str(p) for c in ':\n,')
                for p in (packet, model, ROOT)), 'rutas de montaje no admitidas')
    inputs = packet/'inputs'
    fixed = {inputs/'images/117100671476567.jpg', *(inputs/f'{name}.json' for name in ('fixture','review','assets'))}
    require({p for p in inputs.rglob('*') if not p.is_dir()} == fixed
            and all(p.is_file() and p == p.resolve() for p in fixed), 'inputs del worker divergentes')
    assets = read(inputs/'assets.json')['assets']
    require(len(assets) == 1 and assets[0]['logical_path'] == 'images/117100671476567.jpg', 'asset divergente')
    for name, (size, _) in MODEL_FILES['qwen3-vl-8b'].items():
        p = model/name
        require(p.is_file() and not p.is_symlink() and p.stat().st_size == size, 'shard ausente o de otro tamaño')
    auxiliaries = {p for p in model.iterdir() if p.suffix in ('.json', '.txt')}
    require(all((model/n) in auxiliaries for n in ('config.json','preprocessor_config.json','model.safetensors.index.json',
                'tokenizer.json','tokenizer_config.json','chat_template.json')), 'snapshot incompleto')
    immutable = {*fixed, *auxiliaries, packet/'context.json', packet/'ranking.json', packet/'sources.json',
                 RUNNER, Path(__file__).resolve(), LEASE_CODE, host.HOST_CODE, Path(docker.__file__),
                 ROOT/'research/dq_pilot53_supervisor.py', *ROOT.glob('src/**/*.py')}
    require(all(p.is_file() and p == p.resolve() for p in immutable), 'enlace o archivo no verificable')
    return {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(immutable)}


def build_plan(expected, *, files, image_id):
    op = expected['operation_id']
    require(HEX_RE.fullmatch(op) and expected['component'] == 'qwen3_vl_final' and expected['mode'] == 'real'
            and expected['model'] == MODEL and expected['policy_sha256'] == POLICY_SHA256
            and image_id == IMAGE, 'identidad de operación V4 inválida')
    return dict(contract_version='atlas-final-v4-h11-one-shot-v1', operation_id=op,
                operation_sha256=digest(expected), mode='real', image_id=image_id,
                policy_sha256=POLICY_SHA256, container_name=f'atlas-final-v4-{op}', files=files,
                timeout_seconds=TIMEOUT, maximum_launches=1, retries=0)


def prepare(source, packet, model):
    files = {n: source/f'{n}.json' for n in ('fixture','asset-manifest','reviewed-claims')}
    original, assets, review = (read(p) for p in files.values())
    require(original['fixture_id'].startswith('h11-visual-fixture-sha256-')
            and assets['fixture_id'] == review['fixture_id'] == original['fixture_id']
            and assets['fixture_sha256'] == hashlib.sha256(files['fixture'].read_bytes()).hexdigest()
            and assets['terms_review_confirmed_by_operator'] is True and review['review_status'] == 'complete', 'fuentes H11 divergentes')
    description = original['baseline']['text']
    ranking = dict(original['baseline'], ground_truth_used=False)
    require(len(ranking['results']) == 10 and ranking['kind'] == 'es_original' and ranking['gallery_id'] == 'madrid-50m'
            and original['policy']['ground_truth_used'] is False
            and ranking['text_sha256'] == hashlib.sha256(description.encode()).hexdigest(), 'ranking H11 divergente')
    cid = ranking['results'][0]['candidate_id']
    image_id = '117100671476567'  # primera perspectiva por distancia dentro del Top-1, sin consultar veredictos
    a, = [x for x in original['associations'] if x['candidate_id'] == cid and x['image_id'] == image_id]
    media, = [x for x in assets['assets'] if x['image_id'] == image_id]
    require(a in assets['associations'] and media['camera_type'] == 'perspective' and media['status'] in ('downloaded','reused')
            and media['license'] == 'CC-BY-SA-4.0' and media['logical_path'] == f'images/{image_id}.jpg', 'asociación/licencia divergente')
    jpeg = (source/media['logical_path']).read_bytes()
    require(hashlib.sha256(jpeg).hexdigest() == media['sha256'] and len(jpeg) == media['size_bytes'], 'JPEG divergente')
    context = dict(description=description, request=visual_request(ranking=ranking, description=description, depth=10))
    fixture = prepare_v4(context, [dict(provider='mapillary', candidate_id=cid, image_id=image_id,
                                      image_sha256=media['sha256'], sequence_id=a['sequence_id'])])
    claims = fixture['claims']['claims']
    selected, = [c for c in claims if c['kind'] == 'object_presence' and c['value']['object_type'] == 'intersection'
                 and not c['requires_orientation'] and not c['requires_ocr']]
    def semantic(c):
        return {**{k: v for k, v in c.items() if k not in ('claim_id','value')},
                'value': {k: v for k, v in c['value'].items() if k != 'entity_id'}}
    historical, = [r for r in review['records'] if r['decision'] == 'approved' and semantic(r['claim']) == semantic(selected)]
    narrowed = dict(fixture_id=fixture['fixture_id'], review_status='complete', records=[
        dict(claim=c, decision='approved' if c == selected else 'rejected',
             reason='equivalencia literal con claim H11 revisado' if c == selected else 'fuera del smoke de una llamada') for c in claims])
    packet.mkdir(mode=0o700)
    (packet/'inputs/images').mkdir(parents=True)
    publish(packet/media['logical_path'].replace('images/', 'inputs/images/', 1), jpeg)
    docs = {'context.json': context, 'ranking.json': ranking, 'inputs/fixture.json': fixture,
            'inputs/assets.json': {'assets': [media]}, 'inputs/review.json': narrowed,
            'sources.json': dict(historical_review=historical, association=a,
                                 hashes={n: hashlib.sha256(p.read_bytes()).hexdigest() for n,p in files.items()})}
    for name, document in docs.items():
        publish(packet/name, native_bytes(document))
    expected = dict(session_id='private-h11-v4', operation_id=uuid4().hex+uuid4().hex, component='qwen3_vl_final',
                    mode='real', model=MODEL, policy_sha256=POLICY_SHA256, model_path=str(model))
    plan = build_plan(expected, files=seal_files(packet, model), image_id=IMAGE)
    publish(packet/'pending.json', native_bytes(dict(expected=expected, plan=plan)))
    publish(packet/'approval.request.json', native_bytes(dict(contract_version='atlas-dq53-operator-approval-v1',
        operation_sha256=plan['operation_sha256'], plan_sha256=digest(plan), expires_at=None,
        mode='real', maximum_launches=1, approved=False)))


class V4Port(docker.DockerCT2LPort):
    # Reutiliza inspección, armado, monitor de memoria, parada y postflight de Docker CT2L.
    def __init__(self, expected, plan, packet, lease):
        self.expected, self.plan, self.packet, self.lease = expected, plan, packet, lease
        self.output, self.model = packet/'out', Path(expected['model_path'])

    def _live(self):
        require(seal_files(self.packet, self.model) == self.plan['files'], 'sello V4 divergente')

    def preflight(self, plan):
        self._live()
        require(host.command('docker','image','inspect',IMAGE,'--format','{{.Id}} {{.Architecture}}').strip() == f'{IMAGE} arm64'
                and (host.CGROUPS/'cgroup.controllers').is_file() and host._other_pipeline_absent()
                and not host.ollama_models(), 'imagen, cgroup o exclusión no verificables')
        return dict(host._stable(self.packet), exclusive_pipeline_checked=True,
                    expected_operation_sha256=digest(self.expected), verified_plan_sha256=digest(plan))

    def _create_command(self):
        p = self.plan
        return ['docker','create','--pull','never','--name',p['container_name'],'--label',
                f"atlas.dq.operation-sha256={p['operation_sha256']}", '--gpus','all','--restart','no','--network','none',
                '--read-only','--ipc','private','--user',f'{os.getuid()}:{os.getgid()}',
                '--cap-drop','ALL','--security-opt','no-new-privileges','--pids-limit','128',
                '--tmpfs','/tmp:rw,noexec,nosuid,size=1g','-e','HOME=/tmp','-e','HF_HOME=/tmp/hf',
                '-e','HF_HUB_OFFLINE=1','-e','TRANSFORMERS_OFFLINE=1','-e','CUDA_VISIBLE_DEVICES=0',
                '-v',f'{ROOT}/src:/job/src:ro','-v',f'{RUNNER}:/job/scripts/runner.py:ro',
                '-v',f'{self.packet}/inputs:/inputs:ro','-v',f'{self.model}:/model:ro',
                '-v',f'{self.output}:/run-output:rw', '-w','/job','--entrypoint','python',IMAGE,
                '-IB','-c',docker.GATE,str(TIMEOUT),'/job/scripts/runner.py','--fixture','/inputs/fixture.json',
                '--assets','/inputs/assets.json','--reviewed-claims','/inputs/review.json',
                '--model-key','qwen3-vl-8b','--model-path','/model','--output','/run-output/run.json']

    def start(self, plan):
        owner = read(self.lease.owner)
        require(self.lease.host and plan == self.plan and owner['operation_sha256'] == digest(self.expected)
                and owner['mode'] == 'real' and owner['component'] == self.expected['component'], 'sin lease V4 propio')
        self._live()
        require(host._other_pipeline_absent() and not host.ollama_models() and not host._cuda_pids(), 'host ocupado antes de iniciar')
        self.output.mkdir(mode=0o700)
        cid = host.command(*self._create_command(), timeout=15).strip()
        require(HEX_RE.fullmatch(cid) and self._inspect(cid)['State']['Status'] == 'created', 'contenedor no identificado')
        host.command('docker','start',cid,timeout=15)
        state = self._inspect(cid)['State']
        require(state['Running'] and not state['Restarting'] and state['Pid'] > 0, 'proceso sin identidad viva')
        identity = dict(container_id=cid, container_name=plan['container_name'], image_id=IMAGE,
                        pid=state['Pid'], cgroup_path=host._cgroup(state['Pid']), operation_sha256=digest(self.expected))
        _owned(plan, identity)
        return identity


class V4Supervisor(VisualSupervisor):
    modes = ('real',)
    build_plan = staticmethod(build_plan)

    @staticmethod
    def needs_arm(plan):
        return True

    @staticmethod
    def _terminal(expected, verdict, observed, output):
        status, result = verdict['status'], None
        if status == 'SUCCEEDED':
            status = 'FAILED'
            if observed['policy_compliant']:
                try:
                    packet = output.parent
                    context = read(packet/'context.json')
                    paths = {f'{k}_path': packet/'inputs'/f'{k}.json' for k in ('assets','fixture','review')}
                    evidence = evidence_from_v4(context, **paths, run_path=output/'run.json')
                    require(len(evidence['observations']) == 1 and evidence['observations'][0]['status'] == 'valid', 'salida V4 inválida')
                    result = final_visual_ranking(ranking=read(packet/'ranking.json'), description=context['description'],
                                                  depth=10, evidence=evidence, mode='real')
                    status = 'SUCCEEDED'
                except (ValueError, RuntimeError, OSError, KeyError, TypeError):
                    pass
        return dict(operation_id=expected['operation_id'], status=status, result=result, postflight_sha256=digest(observed))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('prepare','run-authorized','reconcile'))
    parser.add_argument('--packet', type=Path, required=True)
    parser.add_argument('--source', type=Path)
    parser.add_argument('--model', type=Path)
    parser.add_argument('--authorization', type=Path)
    parser.add_argument('--approved-sha256')
    a = parser.parse_args()
    packet = a.packet.resolve()
    if a.action == 'prepare':
        prepare(a.source.resolve(), packet, a.model.resolve())
        print(read(packet/'approval.request.json')['plan_sha256'])
        return
    expected, plan = (read(packet/'pending.json')[key] for key in ('expected','plan'))
    lease = StageLease.for_host()
    require(not packet.is_relative_to(lease.root) and not lease.root.is_relative_to(packet), 'paquete y lease deben estar separados')
    worker = V4Port(expected, plan, packet, lease)
    supervisor = V4Supervisor(state=packet/'state', inbox=packet/'private-inbox', lease=lease, worker=worker)
    if a.action == 'reconcile':
        terminal = supervisor.reconcile(expected, output=worker.output)
    else:
        terminal = supervisor.run(expected, plan, authorization=read(a.authorization),
                                  approved_sha256=a.approved_sha256, output=worker.output)
    print(terminal['status'])
    return 0 if terminal['status'] == 'SUCCEEDED' else 1


if __name__ == '__main__':
    raise SystemExit(main())
