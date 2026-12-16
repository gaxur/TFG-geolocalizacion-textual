"""Worker local CPU de Q1–Q3: una autorización y una generación, sin fallback."""
import argparse
import ctypes
import errno
import hashlib
import mmap
import os
from pathlib import Path
import resource
import sys
from threading import Event, Thread
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from research.dq_pilot_cpu_resident import CPUAdmission, TransformersCPUResident, VARIANT, cpu_runtime, deny_sockets, verify_sandbox
from research.dq_pilot_gb10_runtime_v1 import load_and_validate_request
from research.dq_pilot_runtime_manifest_v2 import load_runtime_manifest
from research.dq_pilot_supervised_visual_v1 import VISUAL_STAGES
from scripts.check_dq_pilot53_processor import check_checkpoint_files
from scripts.prepare_dq_pilot52_visual import digest, file_digest, native_bytes, publish, read, require
from scripts.prepare_dq_pilot53_worker import pending_native_documents
from src.tfg_phase0.dialogue_vpr_phase_trace import DialoguePhaseTrace
from scripts.qwen_cpu_parallelism import PARALLELISM, apply_parallelism, sample_worker_cpu


BLOCK_BYTES = 1024**2
PROGRESS_BYTES = 64 * BLOCK_BYTES
# Linux UAPI <linux/fs.h>. Python 3.12 does not expose this flag.
RWF_DONTCACHE = getattr(os, 'RWF_DONTCACHE', 0x80)
UNSUPPORTED_HINT = {errno.EINVAL, errno.ENOSYS, errno.EOPNOTSUPP}
H26_QUERY_PREFIX = '7ba87f0f-d712-4e4b-8b3b-dc0f9f589224-E'


def disable_process_thp():
    # Linux UAPI <linux/prctl.h>. This only affects the worker's address space.
    prctl = ctypes.CDLL(None, use_errno=True).prctl
    prctl.argtypes = (ctypes.c_int, ctypes.c_ulong, ctypes.c_ulong, ctypes.c_ulong, ctypes.c_ulong)
    prctl.restype = ctypes.c_int
    if prctl(41, 1, 0, 0, 0) == -1:  # PR_SET_THP_DISABLE
        error = ctypes.get_errno()
        raise OSError(error, os.strerror(error))
    require(prctl(42, 0, 0, 0, 0) == 1, 'THP sigue habilitado en el worker')  # PR_GET_THP_DISABLE


def _resident_pages(shard, size):
    """mincore consulta residencia sin leer el contenido ni provocar sus fallos de página."""
    pages = (size + mmap.PAGESIZE - 1) // mmap.PAGESIZE
    try:
        with mmap.mmap(shard.fileno(), size, access=mmap.ACCESS_COPY) as mapping:
            address = ctypes.addressof(ctypes.c_char.from_buffer(mapping))
            vector = (ctypes.c_ubyte * pages)()
            mincore = ctypes.CDLL(None, use_errno=True).mincore
            mincore.argtypes = (ctypes.c_void_p, ctypes.c_size_t, ctypes.c_void_p)
            if mincore(address, size, vector) == 0:
                return sum(value & 1 for value in vector)
    except (AttributeError, OSError, ValueError):
        pass
    return None


def _fallback_hint(fd):
    hints = []
    advise = getattr(os, 'posix_fadvise', None)
    for name in ('POSIX_FADV_RANDOM', 'POSIX_FADV_NOREUSE'):
        advice = getattr(os, name, None)
        if advise is not None and advice is not None:
            try:
                advise(fd, 0, 0, advice)
                hints.append(name)
            except OSError as error:
                if error.errno not in UNSUPPORTED_HINT:
                    raise
    return hints


def hash_checkpoint_file(path, size, buffer, *, dropbehind_required=False,
                         observe_residency=False, progress=None):
    digestor = hashlib.sha256()
    total = 0
    next_report = PROGRESS_BYTES
    hints = []
    with path.open('rb', buffering=0) as shard:
        fd = shard.fileno()
        require(os.fstat(fd).st_size == size, 'tamaño del archivo del checkpoint divergente')
        resident = _resident_pages(shard, size) if observe_residency and size else None
        started = time.monotonic_ns()
        dropbehind = sys.platform == 'linux' and hasattr(os, 'preadv')
        with memoryview(buffer) as block:
            while True:
                if dropbehind:
                    try:
                        count = os.preadv(fd, [block], total, RWF_DONTCACHE)
                    except OSError as error:
                        if error.errno not in UNSUPPORTED_HINT or total or dropbehind_required:
                            raise
                        dropbehind = False
                        hints = _fallback_hint(fd)
                        count = shard.readinto(block)
                else:
                    require(not dropbehind_required, 'RWF_DONTCACHE no disponible')
                    if total == 0:
                        hints = _fallback_hint(fd)
                    count = shard.readinto(block)
                if not count:
                    break
                total += count
                require(total <= size, 'el archivo del checkpoint creció durante la lectura')
                digestor.update(block[:count])
                if progress is not None and total >= next_report:
                    progress(total)
                    next_report = total + PROGRESS_BYTES
        require(total == size and os.fstat(fd).st_size == size, 'archivo del checkpoint incompleto')
    return dict(sha256=digestor.hexdigest(), bytes_read=total, read_ns=time.monotonic_ns() - started,
                strategy='RWF_DONTCACHE' if dropbehind else 'buffered', fadvise=hints,
                resident_pages_before=resident, page_bytes=mmap.PAGESIZE)


class Status:
    def __init__(self, control, operation_sha256):
        self.control = control
        self.operation_sha256 = operation_sha256
        self.load_started = None
        self.trace = DialoguePhaseTrace(control / 'phase-resources.jsonl', operation_sha256)

    def emit(self, stage, detail):
        now = time.monotonic_ns()
        if stage == 'MODEL_LOADING':
            self.load_started = now
            self.trace.mark('model_loading_started')
        elif stage == 'MODEL_READY':
            detail = {**detail, 'weight_load_ns': now - self.load_started}
            self.trace.mark('model_loading_finished', weight_load_ns=detail['weight_load_ns'])
        elif stage == 'PROCESSING':
            stage = 'VISUAL_PREPROCESSING'
        elif stage == 'RELEASING':
            self.trace.mark('worker_releasing')
        if stage not in ('CHECKPOINT_VERIFICATION', 'MODEL_LOADING', 'MODEL_READY',
                         'VISUAL_PREPROCESSING', 'VISUAL_ENCODER', 'TEXT_PREFILL',
                         'FIRST_TOKEN', 'GENERATION', 'RELEASING'):
            return
        path = self.control/'progress.json'
        scratch = path.with_suffix('.tmp')
        row = native_bytes(dict(operation_sha256=self.operation_sha256, stage=stage,
                                monotonic_ns=now, **detail))
        scratch.write_bytes(row)
        scratch.replace(path)
        with (self.control/'phases.jsonl').open('ab') as log:
            log.write(row)


def instrument_generation(model, status):
    def once(module, register, stage, event):
        def emit(*_args):
            handle.remove()
            status.emit(stage, dict(event=event, peak_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024))
        handle = getattr(module, register)(emit)

    once(model.model.visual, 'register_forward_pre_hook', 'VISUAL_ENCODER', 'started')
    once(model.model.visual, 'register_forward_hook', 'VISUAL_ENCODER', 'finished')
    once(model.model.language_model, 'register_forward_pre_hook', 'TEXT_PREFILL', 'started')


def limit_text_prefill_mlp(model, status):
    """Limit per-layer MLP temporaries without splitting attention or cache updates."""
    import torch
    from transformers.models.qwen2_5_vl.modeling_qwen2_5_vl import Qwen2MLP

    token_block = 512
    layers = model.model.language_model.layers
    if any(type(layer.mlp) is not Qwen2MLP or layer.mlp.training for layer in layers):
        raise ValueError("MLP textual fuera del perfil de prefill Qwen2.5-VL")
    original = [layer.mlp.forward for layer in layers]

    def limited(forward):
        def apply(hidden_states):
            tokens = hidden_states.shape[-2]
            if tokens <= token_block:
                return forward(hidden_states)
            if not torch.is_inference_mode_enabled() or hidden_states.dtype != torch.bfloat16:
                raise ValueError("El prefill por bloques requiere inferencia BF16")
            output = torch.empty_like(hidden_states)
            for start in range(0, tokens, token_block):
                end = min(start + token_block, tokens)
                output[..., start:end, :].copy_(forward(hidden_states[..., start:end, :]))
            return output
        return apply

    for layer, forward in zip(layers, original, strict=True):
        layer.mlp.forward = limited(forward)

    def restore(*_args):
        handle.remove()
        for layer, forward in zip(layers, original, strict=True):
            layer.mlp.forward = forward

    handle = model.model.language_model.register_forward_hook(restore, always_call=True)
    status.emit("TEXT_PREFILL", {"event": "mlp_blocking_armed", "token_block": token_block})


def trace_cpu(control, stop):
    previous = None
    with (control/'cpu-activity.jsonl').open('ab', buffering=0) as log:
        while not stop.is_set():
            point = sample_worker_cpu(os.getpid(), previous, lightweight=True)
            log.write(native_bytes({key: point[key] for key in (
                'sampled_from_monotonic_ns', 'threads_with_cpu_time', 'threads_seen',
                'minor_faults', 'major_faults', 'delta_thread_ticks', 'clock_ticks_per_second',
            )}))
            previous = point
            stop.wait(2)


def verify_shards(checkpoint, *, status=None, supplementary=None):
    started = time.monotonic_ns()
    if status is not None:
        status.emit('CHECKPOINT_VERIFICATION', dict(event='started', block_bytes=BLOCK_BYTES))
    auxiliary = check_checkpoint_files(checkpoint)
    manifest_path = checkpoint/'atlas-checkpoint-manifest.json'
    manifest = read(manifest_path)
    details = {}
    expected = {row['filename']: row for row in manifest['shards']}
    attest = supplementary is not None
    if attest:
        inventory = {'atlas-checkpoint-manifest.json': file_digest(manifest_path.read_bytes()), **auxiliary}
        inventory.update(supplementary)
        expected.update({name: dict(size_bytes=(checkpoint/name).stat().st_size, sha256=value)
                         for name, value in inventory.items()})
    verified = 0
    buffer = bytearray(BLOCK_BYTES)
    for name, row in expected.items():
        def report(count):
            status.emit('CHECKPOINT_VERIFICATION', dict(event='reading', file=name,
                        file_bytes_read=count, bytes_verified=verified))

        result = hash_checkpoint_file(
            checkpoint/name, row['size_bytes'], buffer, dropbehind_required=attest,
            observe_residency=name.endswith('.safetensors'), progress=report if status is not None else None,
        )
        require(result['sha256'] == row['sha256'], 'SHA-256 del checkpoint divergente')
        verified += result['bytes_read']
        details[name] = result
        if status is not None:
            status.emit('CHECKPOINT_VERIFICATION', dict(event='file_verified', file=name,
                        bytes_verified=verified, **result))
    metrics = dict(verification_ns=time.monotonic_ns() - started, bytes_verified=verified,
                   shard_count=len(manifest['shards']), block_bytes=BLOCK_BYTES)
    if status is not None:
        status.emit('CHECKPOINT_VERIFICATION', dict(event='complete', **metrics))
    if attest:
        publish(status.control/'checkpoint-verification.json', native_bytes(dict(
            operation_sha256=status.operation_sha256, files=details,
            model_loads=0, generate_calls=0, **metrics)))
    return {row['filename']: row['sha256'] for row in manifest['shards']}


def wait_for_arm(control, operation_sha256):
    deadline = time.monotonic() + 30
    while not (control/'armed').is_file():
        require(time.monotonic() < deadline, 'supervisor no armó el worker')
        time.sleep(.05)
    require(read(control/'armed')['operation_sha256'] == operation_sha256,
            'identidad de gate CPU divergente')


def verification_only(args):
    document = read(args.verification_plan)
    plan = document['plan']
    expected = document['expected']
    require(document['plan_sha256'] == digest(plan) and plan['operation_sha256'] == digest(expected)
            and expected['purpose'] == 'checkpoint_sha256_only'
            and expected['checkpoint'] == str(args.checkpoint)
            and file_digest(Path(__file__).read_bytes()) == plan['files']['cpu_worker']
            and args.control.parent == args.verification_plan.parent.parent
            and args.control.name == 'dq56-control', 'plan de verificación divergente')
    require(not {'torch', 'transformers'} & sys.modules.keys(), 'verificación importó el modelo')
    wait_for_arm(args.control, plan['operation_sha256'])
    require(read(args.control/'authorization.json') == dict(
            operation_sha256=plan['operation_sha256'], plan_sha256=document['plan_sha256'],
            purpose='checkpoint_sha256_only'), 'autorización interna de verificación divergente')
    status = Status(args.control, plan['operation_sha256'])
    print(verify_shards(args.checkpoint, status=status, supplementary=expected['supplementary']), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('packet', 'control', 'checkpoint', 'output'):
        parser.add_argument('--'+name, type=Path, required=name in ('control', 'checkpoint'))
    parser.add_argument('--verification-plan', type=Path)
    parser.add_argument('--validate-only', action='store_true')
    args = parser.parse_args()
    verify_sandbox()
    deny_sockets()
    if args.verification_plan is not None:
        require(not args.validate_only and args.packet is None and args.output is None, 'modo de solo verificación divergente')
        return verification_only(args)
    require(args.packet is not None and args.output is not None, 'faltan rutas del worker CPU')
    manifest_path = args.packet/'plan.pending.json'
    manifest = read(manifest_path)
    plan = manifest['plan']
    require(manifest['plan_sha256'] == digest(plan)
            and plan['execution_variant'] == VARIANT and plan['stage'] in VISUAL_STAGES and not args.output.exists(), 'gate CPU divergente')
    require(file_digest(Path(__file__).read_bytes()) == plan['files']['cpu_worker'], 'worker CPU divergente')
    request, request_sha = load_and_validate_request(args.packet/'request.json')
    require(request_sha == plan['request_sha256'] and request['round_index'] == int(plan['stage'][1:]), 'solicitud CPU divergente')
    h26 = request['query_id'] == f"{H26_QUERY_PREFIX}{request['round_index']}"
    if h26:
        disable_process_thp()
        require(not {'torch', 'numpy', 'transformers'} & sys.modules.keys(), 'perfil CPU aplicado demasiado tarde')
        os.environ.update(PARALLELISM['env'])
    if args.validate_only:
        check_checkpoint_files(args.checkpoint)
        require(not {'torch', 'transformers'} & sys.modules.keys(), 'preflight CPU importó el modelo')
        print(native_bytes(dict(status='PASS_NO_INFERENCE', operation_sha256=plan['operation_sha256'],
                plan_sha256=manifest['plan_sha256'], execution_variant=VARIANT, generate_calls=0,
                thp_disabled=h26, thread_profile=PARALLELISM if h26 else None)).decode(), end='')
        return

    wait_for_arm(args.control, plan['operation_sha256'])
    pending, _ = pending_native_documents(plan, read(args.packet/'processor.json'),
            manifest_sha256=file_digest(manifest_path.read_bytes()), checkpoint_path=str(args.checkpoint),
            output_path=str(args.output), prior_sha256=plan['files']['prior'])
    auth = read(args.control/'authorization.json')
    require(auth == dict(pending, status='OPERATOR_AUTHORIZED', approved=True, execution_variant=VARIANT,
                         worker_sha256=plan['files']['cpu_worker']), 'autorización interna CPU divergente')

    status = Status(args.control, plan['operation_sha256'])
    if h26:
        status.emit('CHECKPOINT_VERIFICATION', {'event': 'process_memory_profile', 'thp_disabled': True,
                                                'thread_profile': PARALLELISM})
    print(verify_shards(args.checkpoint, status=status), flush=True)
    if h26:
        import torch
        effective = apply_parallelism(torch, PARALLELISM)
        status.emit('CHECKPOINT_VERIFICATION', {'event': 'effective_parallelism', **effective})
    backend = TransformersCPUResident(model_root=args.checkpoint, runtime_manifest=load_runtime_manifest(args.packet/'runtime.json'))
    runtime = cpu_runtime(backend=backend, probe=CPUAdmission(args.output.parent), stage_sink=status,
                          outcome_schema=read(ROOT/'schemas/dq_pilot_host_outcome_v1.schema.json'), keep_resident=False)
    stop_sampler = Event()
    sampler = None
    generation_hooks = {}
    native_generate = backend.generate

    def generate_with_trace(*, request, request_root):
        result = native_generate(request=request, request_root=request_root)
        status.trace.mark('generation_finished', reason=result['termination_reason'],
                          generated_tokens=result['generated_tokens'])
        return result

    def on_generate():
        if h26:
            instrument_generation(backend.model, status)
            if request["round_index"] == 0:
                limit_text_prefill_mlp(backend.model, status)
        generation_hooks.update(status.trace.instrument(backend.model))
        runtime._stage('GENERATION')
        status.trace.mark('generation_started')

    def on_first_token():
        status.trace.mark('first_token')
        if h26:
            status.emit('FIRST_TOKEN', dict(peak_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024))
            status.emit('GENERATION', {'event': 'decoding'})

    backend.generate = generate_with_trace
    backend.on_model_generate = on_generate
    backend.on_first_token = on_first_token
    if h26:
        sampler = Thread(target=trace_cpu, args=(args.control, stop_sampler), daemon=True)
        sampler.start()
    try:
        runtime.execute(request_path=args.packet/'request.json', authorization=auth,
                        operation_root=args.output, identities=auth)
    finally:
        for handle in generation_hooks.values():
            handle.remove()
        stop_sampler.set()
        if sampler is not None:
            sampler.join(timeout=.2)
        runtime.close()


if __name__ == '__main__':
    main()
