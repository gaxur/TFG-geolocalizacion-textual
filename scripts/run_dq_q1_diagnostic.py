"""Ruta diagnóstica one-shot de Q1: preparación y preflight sin inferencia."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import os
from pathlib import Path
import subprocess
import sys
import time

from research import dq_pilot56_host as host
from research.dq_pilot53_supervisor import VisualSupervisor, _snapshot_ok, launch_plan
from research.dq_pilot_stage_lease_v1 import StageLease
from scripts.prepare_dq_pilot52_visual import digest, file_digest, native_bytes, publish, read, require
from scripts.prepare_dq_pilot53_worker import RUNTIME, prepare
from scripts.run_dq_pilot17_generic_worker import DIRECT_H27, select_weight_load
from scripts.run_dq_pilot56_host import current_expected


CODE = Path(__file__).resolve()
MONITOR = 'atlas-dq-q1-diagnostic-monitor-v1'
MEMORY_MAX = 32 * 1024**3  # Límite del cgroup; no representa toda la memoria unificada.
MAX_GLOBAL_PSI_US = 5_000
NS_PER_PSI_US = 200_000  # También se exige ≤0,50 % del intervalo.
MIN_GLOBAL_HEADROOM = 60 * 1024**3
MAX_GLOBAL_SWAP_OUT_PAGES = 1


class DiagnosticGuard(host.MemoryGuard):
    """Permite probar una sola señal global pequeña; no cambia DQ56 v4."""

    def observe(self, sample, *, exited=False):
        previous = self.previous
        result = super().observe(sample, exited=exited)
        if sample['host_available_bytes'] < MIN_GLOBAL_HEADROOM:
            return {**result, 'memory_guard': 'STOP', 'memory_guard_reason': 'diagnostic_host_headroom'}
        if (previous is None or exited or self.warning_at is not None or not sample['cgroup_memory']
                or result['memory_guard_reason'] not in ('host_swap_or_oom', 'host_psi_stall_above_isolated_limit')):
            return result
        elapsed = sample['monotonic_ns'] - previous['monotonic_ns']
        deltas = result['memory_deltas']
        counters = result['blocking_vmstat_deltas']
        psi = max(deltas['host_psi_us'].values())
        # Retener datos originales. No se permite reclaim, swap-in, OOM ni presión local.
        if not (0 < elapsed <= host.CONFIRMATION_NS
                and psi <= min(MAX_GLOBAL_PSI_US, elapsed // NS_PER_PSI_US)
                and (not counters or counters == {'pswpout': MAX_GLOBAL_SWAP_OUT_PAGES})
                and not any(v for k, row in deltas.items() if k.startswith('cgroup_') for v in row.values())):
            return result
        self.warning_at, self.warning_signal, self.pending = sample['monotonic_ns'], 'diagnostic_global_pulse', True
        return {**result, 'memory_guard': 'WARNING', 'memory_guard_reason': 'diagnostic_global_pulse_pending'}


def _read_memory_max(relative):
    return (host.CGROUPS / relative.lstrip('/') / 'memory.max').read_text().strip()


class DiagnosticPort(host.GB10HostPort):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.memory_guard = DiagnosticGuard(allow_warning=True)

    def extra_assets(self):
        return {'diagnostic_launcher': CODE}

    def verify_packet(self):
        assets = super().verify_packet()
        select_weight_load(read(assets['request']), self.plan['operation_sha256'], read(assets['prior']),
                           read(self.packet/'plan.pending.json'), self.plan['files']['prior'])
        return assets

    def preflight(self, plan):
        snap = super().preflight(plan)
        require(snap['host_available_bytes'] >= MIN_GLOBAL_HEADROOM, 'margen diagnóstico insuficiente')
        # Probar un cgroup efímero sin modelo, pesos, imports CUDA ni StageLease propio.
        probe = ('from pathlib import Path; '
                 'group = Path("/proc/self/cgroup").read_text().strip().split(":", 2)[2]; '
                 'print((Path("/sys/fs/cgroup") / group.lstrip("/") / "memory.max").read_text().strip())')
        limit = host.command('systemd-run', '--user', '--quiet', '--wait', '--pipe', '--collect',
                             '--property=RuntimeMaxSec=5s', f'--property=MemoryMax={MEMORY_MAX}',
                             '--', str(host.PYTHON), '-IB', '-c', probe).strip()
        require(limit == str(MEMORY_MAX), 'límite diagnóstico no verificable')
        return {**snap, 'diagnostic_memory_max_bytes': MEMORY_MAX, 'diagnostic_monitor': MONITOR}

    def arm(self, identity):
        require(self._ours(identity)['MainPID'] == str(identity['pid']), 'PID propio ya no activo')
        host.command('systemctl', '--user', 'set-property', '--runtime', identity['unit'], f'MemoryMax={MEMORY_MAX}')
        require(_read_memory_max(identity['cgroup_path']) == str(MEMORY_MAX), 'límite de cgroup no aplicado')
        super().arm(identity)

    def _monitor_memory(self, identity, *, exited=False):
        # El sondeo y el control de identidad son los del host; el veredicto y su etiqueta son diagnósticos.
        try:
            sample = host._memory_sample(identity['cgroup_path'], exited=exited)
            verdict = self.memory_guard.observe(sample, exited=exited)
        except (OSError, ValueError, KeyError, subprocess.SubprocessError) as exc:
            sample = dict(monotonic_ns=time.monotonic_ns(), memory_telemetry_error=type(exc).__name__)
            verdict = dict(memory_guard='STOP', memory_guard_reason='memory_telemetry_unavailable')
        with (self.control/'monitor.jsonl').open('ab') as log:
            log.write(native_bytes({**sample, **verdict, 'operation_sha256': self.plan['operation_sha256'],
                                   'memory_monitor_version': MONITOR}))
        return sample, verdict

    def postflight(self, identity):
        observed = super().postflight(identity)
        snapshot = observed['host_snapshot']
        if 'memory_monitor' in snapshot:
            snapshot['memory_monitor']['version'] = MONITOR
        snapshot['diagnostic_launcher_sha256'] = self.plan['files']['diagnostic_launcher']
        return observed


def open_package(root, *, lease, api_port):
    root = root.resolve(strict=True)
    require(root.parent == lease.root.parent/'dq-integrated-e0', 'paquete fuera de la raíz operativa supervisada')
    expected = read(root/'expected.json')
    packet = root/'packet'
    plan = read(packet/'plan.pending.json')['plan']
    target = read(packet/'host-target.json')
    output = root/'execution'
    require(expected['mode'] == 'real' and expected['stage'] == 'E0'
            and root.name == f"dialoguevpr-q1-{expected['operation_id']}"
            and plan == launch_plan(expected, files=plan['files'], image_id=None)
            and 'diagnostic_launcher' in plan['files'], 'se requiere plan diagnóstico real de Q1')
    worker = DiagnosticPort(plan=plan, packet=packet, checkpoint=Path(target['checkpoint']), control=root/'dq56-control',
                            output=output, fetch_expected=lambda: current_expected(api_port, expected['session_id']),
                            lease=lease)
    # Comprobar también al reconciliar: no ejecutar ni certificar con un lanzador divergente.
    require(plan['files']['diagnostic_launcher'] == file_digest(CODE.read_bytes()), 'lanzador diagnóstico divergente')
    return expected, worker


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest='action', required=True)
    for action in ('prepare', 'preflight', 'run-authorized', 'reconcile'):
        sub = subs.add_parser(action)
        sub.add_argument('--package', type=Path, required=True, help='directorio de la operación')
        if action == 'prepare':
            for key in ('panel', 'media', 'checkpoint'):
                sub.add_argument('--'+key, type=Path, required=True)
            sub.add_argument('--weight-load', choices=(DIRECT_H27,))
        else:
            sub.add_argument('--api-port', type=int, required=True)
        if action == 'run-authorized':
            sub.add_argument('--authorization', type=Path, required=True)
            sub.add_argument('--approved-sha256', required=True)
    args = parser.parse_args()
    root = args.package.resolve(strict=True)
    require(Path(sys.prefix) == host.PYTHON.parent.parent, 'se requiere el intérprete histórico')
    if args.action == 'prepare':
        require(os.environ.get('CUDA_VISIBLE_DEVICES') == '', 'preparar sin CUDA')
        manifest = prepare(read(root/'expected.json'), read(root/'context.json'), read(args.panel),
                           media=args.media.resolve(strict=True), checkpoint=args.checkpoint.resolve(strict=True),
                           packet=root/'packet', host_output=root/'execution', image_id=None,
                           host_runtime=host.runtime_receipt(host.PYTHON, RUNTIME), extra_assets={'diagnostic_launcher': CODE},
                           weight_load_variant=args.weight_load)
        print(manifest['plan_sha256'])
        return
    lease = StageLease.for_host()
    expected, worker = open_package(root, lease=lease, api_port=args.api_port)
    if args.action == 'preflight':
        with lease._guard(reject_busy=True):
            require(not lease.owner.exists() and not (lease.root/f'{digest(expected)}.claim.json').exists(),
                    'StageLease ocupado u operación consumida')
            snap = worker.preflight(worker.plan)
            require(_snapshot_ok(snap) and snap['exclusive_pipeline_checked'] is True
                    and snap['expected_operation_sha256'] == digest(expected)
                    and snap['verified_plan_sha256'] == digest(worker.plan), 'preflight diagnóstico no conforme')
            result = {**snap, 'checked_at_utc': datetime.now(timezone.utc).isoformat(), 'status': 'PASS_NO_INFERENCE'}
            print(native_bytes(result).decode(), end='')
        return
    supervisor = VisualSupervisor(state=root/'state', inbox=root.parent/'inbox',
                                  lease=lease, worker=worker)
    if args.action == 'run-authorized':
        result = supervisor.run(expected, worker.plan, output=worker.output,
                                authorization=read(args.authorization), approved_sha256=args.approved_sha256)
    else:
        result = supervisor.reconcile(expected, output=worker.output)
    print(native_bytes({key: result[key] for key in ('session_id', 'operation_id', 'status', 'output_sha256')}).decode(), end='')


if __name__ == '__main__':
    main()
