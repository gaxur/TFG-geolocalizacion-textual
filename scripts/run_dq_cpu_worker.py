"""Worker local CPU de Q1–Q3: una autorización y una generación, sin fallback."""
import argparse
import hashlib
import os
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from research.dq_pilot_cpu_resident import CPUAdmission, TransformersCPUResident, VARIANT, cpu_runtime, deny_sockets, verify_sandbox
from research.dq_pilot_gb10_runtime_v1 import load_and_validate_request
from research.dq_pilot_runtime_manifest_v2 import load_runtime_manifest
from research.dq_pilot_supervised_visual_v1 import VISUAL_STAGES
from scripts.check_dq_pilot53_processor import check_checkpoint_files
from scripts.prepare_dq_pilot52_visual import digest, file_digest, native_bytes, read, require
from scripts.prepare_dq_pilot53_worker import pending_native_documents


def verify_shards(checkpoint):
    check_checkpoint_files(checkpoint)
    manifest = read(checkpoint/'atlas-checkpoint-manifest.json')
    for row in manifest['shards']:
        with (checkpoint/row['filename']).open('rb') as shard:
            require(os.fstat(shard.fileno()).st_size == row['size_bytes']
                    and hashlib.file_digest(shard, 'sha256').hexdigest() == row['sha256'], 'shard divergente')
    return {row['filename']:row['sha256'] for row in manifest['shards']}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('packet', 'control', 'checkpoint', 'output'):
        parser.add_argument('--'+name, type=Path, required=True)
    parser.add_argument('--validate-only', action='store_true')
    args = parser.parse_args()
    verify_sandbox()
    deny_sockets()
    manifest_path = args.packet/'plan.pending.json'
    manifest = read(manifest_path)
    plan = manifest['plan']
    require(manifest['plan_sha256'] == digest(plan)
            and plan['execution_variant'] == VARIANT and plan['stage'] in VISUAL_STAGES and not args.output.exists(), 'gate CPU divergente')
    require(file_digest(Path(__file__).read_bytes()) == plan['files']['cpu_worker'], 'worker CPU divergente')
    request, request_sha = load_and_validate_request(args.packet/'request.json')
    require(request_sha == plan['request_sha256'] and request['round_index'] == int(plan['stage'][1:]), 'solicitud CPU divergente')
    if args.validate_only:
        check_checkpoint_files(args.checkpoint)
        require(not {'torch', 'transformers'} & sys.modules.keys(), 'preflight CPU importó el modelo')
        print(native_bytes(dict(status='PASS_NO_INFERENCE', operation_sha256=plan['operation_sha256'],
                plan_sha256=manifest['plan_sha256'], execution_variant=VARIANT, generate_calls=0)).decode(), end='')
        return

    deadline = time.monotonic()+30  # IPC de arranque, no limita carga ni generación.
    while not (args.control/'armed').is_file():
        require(time.monotonic() < deadline, 'supervisor no armó el worker')
        time.sleep(.05)
    armed = read(args.control/'armed')
    require(armed['operation_sha256'] == plan['operation_sha256'], 'identidad de gate CPU divergente')
    pending, _ = pending_native_documents(plan, read(args.packet/'processor.json'),
            manifest_sha256=file_digest(manifest_path.read_bytes()), checkpoint_path=str(args.checkpoint),
            output_path=str(args.output), prior_sha256=plan['files']['prior'])
    auth = read(args.control/'authorization.json')
    require(auth == dict(pending, status='OPERATOR_AUTHORIZED', approved=True, execution_variant=VARIANT,
                         worker_sha256=plan['files']['cpu_worker']), 'autorización interna CPU divergente')

    class Status:
        def emit(self, stage, detail):
            if stage in ('MODEL_LOADING', 'PROCESSING', 'GENERATING', 'RELEASING'):
                path = args.control/'progress.json'
                scratch = path.with_suffix('.tmp')
                scratch.write_bytes(native_bytes({'operation_sha256':plan['operation_sha256'], 'stage':stage}))
                scratch.replace(path)

    status = Status()
    status.emit('MODEL_LOADING', {})
    print(verify_shards(args.checkpoint), flush=True)
    backend = TransformersCPUResident(model_root=args.checkpoint, runtime_manifest=load_runtime_manifest(args.packet/'runtime.json'))
    runtime = cpu_runtime(backend=backend, probe=CPUAdmission(args.output.parent), stage_sink=status,
                          outcome_schema=read(ROOT/'schemas/dq_pilot_host_outcome_v1.schema.json'), keep_resident=False)
    try:
        runtime.execute(request_path=args.packet/'request.json', authorization=auth,
                        operation_root=args.output, identities=auth)
    finally:
        runtime.close()


if __name__ == '__main__':
    main()
