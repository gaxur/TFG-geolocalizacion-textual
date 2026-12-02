"""Paquete pendiente, ejecución autorizada o reconciliación CT2L (sin reintentos)."""
import argparse
from pathlib import Path

from research.dq_pilot_stage_lease_v1 import StageLease
from research.dq_supervised_ct2l import (
    IMAGE_ID, CT2LSupervisor, DockerCT2LPort, asset_hashes, digest, launch_plan, native_bytes, publish, read, require,
)
from scripts.run_dq_pilot56_host import current_expected


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='action', required=True)
    for name in ('prepare', 'run-authorized', 'reconcile'):
        call = sub.add_parser(name)
        call.add_argument('--packet', required=True, type=Path)
        if name != 'prepare':
            call.add_argument('--inbox', required=True, type=Path)
            call.add_argument('--state', required=True, type=Path)
        if name != 'reconcile':
            call.add_argument('--api-port', required=True, type=int)
        if name == 'run-authorized':
            call.add_argument('--authorization', required=True, type=Path)
            call.add_argument('--approved-sha256', required=True)
        if name == 'prepare':
            call.add_argument('--session', required=True)
            call.add_argument('--loader', choices=('direct_mmap', 'legacy'), default='direct_mmap')
            for field in ('resource-root','clip','output'):
                call.add_argument('--'+field, required=True, type=Path)
    args = parser.parse_args()
    packet = args.packet.resolve()
    if args.action == 'prepare':
        expected = current_expected(args.api_port, args.session)
        target = dict(resource_root=str(args.resource_root.resolve()), clip=str(args.clip.resolve()),
                      output=str(args.output.resolve()), loader=args.loader)
        require(not Path(target['output']).exists(), 'salida CT2L ya existe')
        plan = launch_plan(expected, files=asset_hashes(expected, target), image_id=IMAGE_ID)
        packet.mkdir(mode=0o700)
        publish(packet/'pending.json', native_bytes(dict(expected=expected, target=target, plan=plan, approved=False)))
        print(digest(plan))
        return
    manifest = read(packet/'pending.json')
    expected, target, plan = (manifest[k] for k in ('expected','target','plan'))
    require(manifest['approved'] is False and plan['files']['targets'] == digest(target), 'paquete CT2L divergente')
    lease = StageLease.for_host()
    output = Path(target['output']).resolve()
    inbox = args.inbox.resolve()
    require(all(not a.is_relative_to(b) and not b.is_relative_to(a)
                for a in (output, packet) for b in (inbox, lease.root)), 'separar worker, buzón y lease CT2L')
    fetch = None if args.action == 'reconcile' else lambda: current_expected(args.api_port, expected['session_id'])
    worker = DockerCT2LPort(expected, plan, target, lease=lease, fetch_expected=fetch)
    supervisor = CT2LSupervisor(state=args.state.resolve(), inbox=inbox, lease=lease, worker=worker)
    if args.action == 'reconcile':
        terminal = supervisor.reconcile(expected, output=worker.output)
    else:
        terminal = supervisor.run(expected, plan, authorization=read(args.authorization),
                                  approved_sha256=args.approved_sha256, output=worker.output)
    print(native_bytes({k: terminal[k] for k in ('session_id','operation_id','status','output_sha256')}).decode().strip())


if __name__ == '__main__':
    main()
