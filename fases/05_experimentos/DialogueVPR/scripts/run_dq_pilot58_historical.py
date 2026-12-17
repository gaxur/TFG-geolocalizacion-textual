"""Único caso H27 A0/R0: preparar/verificar en CPU; no usa FastAPI ni su buzón."""
from __future__ import annotations

import argparse
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import sys
from uuid import uuid4

from backend.atlas_api.dq_historical_replay import CASE, SOURCES, HistoricalReplay, verified_bytes
from research.dq_pilot53_supervisor import HISTORICAL, MODEL_REVISION, POLICY_SHA256, VisualSupervisor, launch_plan
from research.dq_pilot56_host import GB10HostPort, HOST_CODE, PYTHON, ROOT, runtime_receipt
from research.dq_pilot_stage_lease_v1 import LEASE_CODE, StageLease
from scripts.check_dq_pilot53_processor import processor_check
from scripts.prepare_dq_pilot52_visual import digest, file_digest, native_bytes, publish, read, require
from scripts.prepare_dq_pilot53_worker import RUNTIME, SCHEMA, WORKER

FILES = {'ranking':'ranking', 'panel':'panel', 'lineage':'lineage', 'request':'request', 'normalized_runtime':'runtime'}
TOP20 = '0b0fecb837997db556df21b1b1f37fcf292dad8bb25fa75ed707e72d4fa579d0'
CODE = Path(__file__).resolve()
PACKAGE_CONTRACT = 'atlas-dq58-h27-validation-v1'


def make_expected(request, operation_id, valid_until):
    inp = dict(request=request, source_case=CASE, source_session_id=request['session_id'], valid_until=valid_until,
               request_sha256=SOURCES['request'][1], ranking_sha256=SOURCES['ranking'][1],
               reserve_sha256=TOP20, panel_sha256=SOURCES['panel'][1])
    return dict(contract_version=PACKAGE_CONTRACT, mode=HISTORICAL, component='dq_pilot', stage='E0',
                session_id=f'dq-validation-h27-{operation_id}', operation_id=operation_id, model_revision=MODEL_REVISION,
                configuration_sha256=file_digest(RUNTIME.read_bytes()), policy_sha256=POLICY_SHA256,
                input=inp, input_sha256=digest(inp), ground_truth_used=False)


def prepare(root, archive, checkpoint, valid_until):
    now = datetime.now(timezone.utc)
    expiry = datetime.fromisoformat(valid_until.replace('Z', '+00:00'))
    require(expiry.tzinfo is not None and now < expiry <= now + timedelta(days=2), 'caducidad ausente o fuera de 48 h')
    root = root.resolve()
    archive = archive.resolve(strict=True)
    require(root != archive and not archive.is_relative_to(root) and not root.exists(), 'destino histórico no es nuevo')
    source = HistoricalReplay(archive)
    require(source.provenance['top20_sha256'] == TOP20, 'reserva histórica divergente')
    files = {name:verified_bytes(archive, *SOURCES[key]) for name,key in FILES.items()}
    root.mkdir(mode=0o700)
    packet = root/'packet'
    output = root/'run'/'operation'
    output.parent.mkdir(mode=0o700)
    for key, blob in files.items():
        publish(packet/f'{key.replace("_", "-")}.json', blob)
    for ref, blob in source.media.items():
        publish(packet/'media'/f'{ref}.jpg', blob)
    request = json.loads(files['request'])
    expected = make_expected(request, str(uuid4()), valid_until)
    files.update(reserve=native_bytes({'ranking_sha256':SOURCES['ranking'][1], 'results':source.rows[:20]}),
                 runtime=RUNTIME.read_bytes(), host_runtime=native_bytes(runtime_receipt(PYTHON, RUNTIME)),
                 processor=native_bytes(processor_check(packet/'request.json', checkpoint, sha256=SOURCES['request'][1])),
                 prior=native_bytes(dict(prior_launch_for_validation_operation=False, source_case=CASE, approved=False,
                                         archived_final_sha256=SOURCES['final'][1])),
                 host_target=native_bytes(dict(packet=str(packet), checkpoint=str(checkpoint), output=str(output))),
                 worker=WORKER.read_bytes(), outcome_schema=SCHEMA.read_bytes(),
                 runtime_implementation=(ROOT/'research/dq_pilot_gb10_runtime_v1.py').read_bytes(),
                 supervisor=(ROOT/'research/dq_pilot53_supervisor.py').read_bytes(), host_adapter=HOST_CODE.read_bytes(),
                 host_isolation=(ROOT/'research/dq_pilot56_isolation.py').read_bytes(),
                  historical_adapter=CODE.read_bytes(), stage_lease=LEASE_CODE.read_bytes())
    require(file_digest(files['reserve'].removesuffix(b'\n')) == TOP20, 'serialización de la reserva divergente')
    for name in ('reserve','runtime','host_runtime','processor','host_target'):
        publish(packet/f'{name.replace("_", "-")}.json', files[name])
    publish(packet/'prior-run.json', files['prior'])
    plan = launch_plan(expected, files={key:file_digest(blob) for key,blob in files.items()}, image_id=None)
    manifest = dict(plan=plan, plan_sha256=digest(plan), approved=False, gpu_authorized=False)
    publish(packet/'plan.pending.json', native_bytes(manifest))
    publish(root/'expected.json', native_bytes(expected))
    _, port = open_package(root)
    port.verify_packet()
    return manifest


class HistoricalPort(GB10HostPort):
    mode = HISTORICAL

    def extra_assets(self):
        return {'historical_adapter':CODE}

    def verify_packet(self):
        assets = super().verify_packet()
        require(all(file_digest(assets[name].read_bytes()) == SOURCES[key][1] for name,key in FILES.items())
                and digest(read(assets['reserve'])) == TOP20 and self.plan['source_case'] == CASE,
                'ranking, panel o solicitud no son los originales de H27')
        require(digest(self.fetch_expected()) == self.plan['operation_sha256'], 'operación histórica en disco divergente')
        return assets


class HistoricalSupervisor(VisualSupervisor):
    modes = (HISTORICAL,)

    def __init__(self, root, *, lease, worker):
        super().__init__(state=root/'supervisor', inbox=None, lease=lease, worker=worker)
        self.evidence = root/'evidence'/'validation-result.json'

    def _terminal(self, expected, verdict, observed, output):
        # Reutilizar el validador estricto DQ53 como función pura. La proyección
        # interna nunca se escribe: ni el diario ni la evidencia son Terminal API.
        validation_view = {**expected, 'mode':'real'}
        native = super()._terminal(validation_view, verdict,
            {**observed, 'lease_operation_sha256':digest(validation_view)}, output)
        return dict(contract_version='atlas-dq58-historical-evidence-v1', mode=HISTORICAL, source_case=CASE,
            production_session=False, session_id=expected['session_id'], operation_id=expected['operation_id'],
            operation_sha256=digest(expected), model_revision=expected['model_revision'], status=native['status'],
            request_sha256=expected['input']['request_sha256'], question_en=native['result']['question'] if native['result'] else None,
            native_result_sha256=native['output_sha256'], postflight_sha256=digest(observed), release=native['release'],
            process=native['process'], ground_truth_used=False)

    def _publish(self, plan, terminal):
        publish(self.evidence, native_bytes({**terminal, 'plan_sha256':digest(plan)}))


def open_package(root, lease=None):
    root = root.resolve(strict=True)
    packet = root/'packet'
    plan = read(packet/'plan.pending.json')['plan']
    target = read(packet/'host-target.json')
    output = root/'run'/'operation'
    require(Path(target['output']) == output and Path(target['packet']) == packet, 'rutas privadas del paquete divergentes')

    def expected():
        raw = read(root/'expected.json')
        frozen = make_expected(read(packet/'request.json'), plan['operation_id'], plan['valid_until'])
        require(raw == frozen and plan == launch_plan(frozen, files=plan['files'], image_id=None), 'plan/operación histórica divergentes')
        return frozen

    worker = HistoricalPort(plan=plan, packet=packet, checkpoint=Path(target['checkpoint']), output=output,
                            control=output.parent/'dq56-control', fetch_expected=expected, lease=lease)
    return expected(), worker


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    for name in ('prepare','verify','run-authorized','reconcile'):
        call = sub.add_parser(name)
        call.add_argument('--package', type=Path, required=True)
        if name == 'prepare':
            call.add_argument('--archive', type=Path, required=True)
            call.add_argument('--checkpoint', type=Path, required=True)
            call.add_argument('--valid-until', required=True)
        if name in ('run-authorized','reconcile'):
            call.add_argument('--lease', type=Path, help='misma raíz de host única de DQ56')
        if name == 'run-authorized':
            call.add_argument('--authorization', type=Path, required=True)
            call.add_argument('--approved-sha256', required=True)
    args = parser.parse_args()
    if args.command == 'prepare':
        require(Path(sys.prefix) == PYTHON.parent.parent, 'preparar con el intérprete histórico')
        result = prepare(args.package, args.archive, args.checkpoint.resolve(strict=True), args.valid_until)
    elif args.command == 'verify':
        _, port = open_package(args.package)
        port.verify_packet()
        result = {'plan_sha256':digest(port.plan), 'gpu_used':False, 'status':'PACKET_VERIFIED_CPU'}
    else:
        root = args.package.resolve(strict=True)
        lease = StageLease.for_host(args.lease)
        require(not lease.root.is_relative_to(root) and not root.is_relative_to(lease.root), 'el lease debe ser común y externo')
        expected, port = open_package(root, lease)
        supervisor = HistoricalSupervisor(root, lease=lease, worker=port)
        if args.command == 'run-authorized':
            result = supervisor.run(expected, port.plan, authorization=read(args.authorization),
                                    approved_sha256=args.approved_sha256, output=port.output)
        else:
            result = supervisor.reconcile(expected, output=port.output)
    print(json.dumps(result, indent=2, sort_keys=True))
