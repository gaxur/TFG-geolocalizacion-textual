"""Comprobación CPU, preparación no autorizada y entrada futura del supervisor host."""
from __future__ import annotations

import argparse
from http.client import HTTPConnection
import json
from pathlib import Path
import re
import sys

from research.dq_pilot53_supervisor import VisualSupervisor
from research.dq_pilot56_host import GB10HostPort, PYTHON, ollama_models, runtime_receipt
from research.dq_pilot_stage_lease_v1 import StageLease
from scripts.prepare_dq_pilot52_visual import read, require
from scripts.prepare_dq_pilot53_worker import RUNTIME, prepare


def current_expected(port, session):
    require(re.fullmatch(r'dq-iterative-[0-9a-f-]{36}', session) and 1 <= port <= 65535, 'sesión/puerto inesperados')
    conn = HTTPConnection('127.0.0.1', port, timeout=4)
    try:
        conn.request('GET', f'/internal/dq-supervised/sessions/{session}/expected')
        response = conn.getresponse()
        require(response.status == 200, 'FastAPI no acredita la operación vigente')
        return json.loads(response.read(1024 * 1024))
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest='action', required=True)
    cpu = subs.add_parser('check-cpu')
    cpu.add_argument('--ollama', action='store_true')
    preparation = subs.add_parser('prepare')
    for field in ('expected','context','panel','media','checkpoint','packet','output'):
        preparation.add_argument('--'+field, type=Path, required=True)
    for kind in ('run-authorized', 'reconcile'):
        sub = subs.add_parser(kind)
        for field in ('expected','packet','state','inbox'):
            sub.add_argument('--'+field, type=Path, required=True)
        sub.add_argument('--lease', type=Path, help='solo la raíz canónica .runtime/stagelease del repositorio principal')
        sub.add_argument('--api-port', type=int, required=True)
        if kind == 'run-authorized':
            sub.add_argument('--authorization', type=Path, required=True)
            sub.add_argument('--approved-sha256', required=True)
    args = parser.parse_args()
    if args.action == 'check-cpu':
        result = runtime_receipt(PYTHON, RUNTIME)
        if args.ollama:
            result['ollama_models'] = ollama_models()
        print(json.dumps(result, indent=2, sort_keys=True))
        return
    if args.action == 'prepare':
        require(Path(sys.prefix) == PYTHON.parent.parent, 'preparar con el intérprete histórico')
        result = prepare(read(args.expected), read(args.context), read(args.panel), media=args.media.resolve(),
                         checkpoint=args.checkpoint.resolve(strict=True), packet=args.packet.resolve(), image_id=None,
                         host_runtime=runtime_receipt(PYTHON, RUNTIME), host_output=args.output.resolve())
        print(result['plan_sha256'])
        return
    expected = read(args.expected)
    packet = args.packet.resolve(strict=True)
    plan = read(packet/'plan.pending.json')['plan']
    target = read(packet/'host-target.json')
    output = Path(target['output'])
    lease = StageLease.for_host(args.lease)
    worker = GB10HostPort(plan=plan, packet=packet, checkpoint=Path(target['checkpoint']), control=output.parent/'dq56-control',
                         output=output, fetch_expected=lambda:current_expected(args.api_port, expected['session_id']), lease=lease)
    supervisor = VisualSupervisor(state=args.state.resolve(), inbox=args.inbox.resolve(), lease=lease, worker=worker)
    if args.action == 'reconcile':
        terminal = supervisor.reconcile(expected, output=output)
    else:
        terminal = supervisor.run(expected, plan, authorization=read(args.authorization), approved_sha256=args.approved_sha256, output=output)
    print(json.dumps({key:terminal[key] for key in ('session_id','operation_id','status','output_sha256')}))


if __name__ == '__main__':
    main()
