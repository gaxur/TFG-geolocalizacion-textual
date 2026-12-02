"""Fase 4. Sonda ATS sobre un tensor BF16 sintético en la GB10 bajo DQ56."""

import argparse
import ctypes as C
from contextlib import ExitStack
from datetime import datetime, timedelta, timezone
from importlib.metadata import version
import mmap
import os
from pathlib import Path
import sys
from time import monotonic, monotonic_ns
from uuid import uuid4

SOURCE = Path(__file__).resolve()
TIMEOUT = 50
MEMORY_MAX = 4 * 1024**3
QWEN_MEMORY_MAX = 32 * 1024**3
QWEN_TIMEOUT = 120
SIDE = 768


class DLDevice(C.Structure):
    _fields_ = [("device_type", C.c_int), ("device_id", C.c_int)]


class DLDataType(C.Structure):
    _fields_ = [("code", C.c_uint8), ("bits", C.c_uint8), ("lanes", C.c_uint16)]


class DLTensor(C.Structure):
    _fields_ = [("data", C.c_void_p), ("device", DLDevice), ("ndim", C.c_int),
                ("dtype", DLDataType), ("shape", C.POINTER(C.c_int64)),
                ("strides", C.POINTER(C.c_int64)), ("byte_offset", C.c_uint64)]


class DLManagedTensor(C.Structure):
    pass


DLDelete = C.CFUNCTYPE(None, C.POINTER(DLManagedTensor))
DLManagedTensor._fields_ = [("dl_tensor", DLTensor), ("manager_ctx", C.c_void_p), ("deleter", DLDelete)]


def cuda_alias(torch, address, shape):
    dimensions = (C.c_int64 * len(shape))(*shape)
    released = []

    @DLDelete
    def release(_):
        released.append(True)

    manager = DLManagedTensor(
        DLTensor(address, DLDevice(2, 0), len(shape), DLDataType(4, 16, 1), dimensions, None, 0),
        None, release,
    )
    capsule_from_ptr = C.pythonapi.PyCapsule_New
    capsule_from_ptr.restype = C.py_object
    capsule_from_ptr.argtypes = (C.c_void_p, C.c_char_p, C.c_void_p)
    alias = torch.from_dlpack(capsule_from_ptr(C.addressof(manager), b"dltensor", None))
    return alias, (manager, dimensions, release, released)


def read_only_mapping(stack, fd, length):
    pages = stack.enter_context(mmap.mmap(fd, length, flags=mmap.MAP_PRIVATE,
                                           prot=mmap.PROT_READ | mmap.PROT_WRITE))
    address = C.addressof(C.c_char.from_buffer(pages))
    libc = C.CDLL(None, use_errno=True)
    libc.mprotect.argtypes = (C.c_void_p, C.c_size_t, C.c_int)
    if libc.mprotect(address, length, mmap.PROT_READ):
        raise OSError(C.get_errno(), "mprotect PROT_READ")
    return address


def check_gb10(torch, trace):
    from scripts.prepare_dq_pilot52_visual import require

    trace("cuda_init_start")
    torch.cuda.init()
    require(torch.cuda.get_device_capability() == (12, 1) and "GB10" in torch.cuda.get_device_name()
            and torch.cuda.is_bf16_supported(including_emulation=False), "GB10/Spark BF16 no disponible")
    cuda = C.CDLL("libcuda.so.1")
    for attribute in (88, 100):
        value = C.c_int()
        require(cuda.cuDeviceGetAttribute(C.byref(value), attribute, 0) == 0 and value.value == 1,
                "Acceso paginable mediante tablas del host no disponible")
    trace("cuda_ready", device=torch.cuda.get_device_name())


def checked_qwen_e0(packet):
    from research.dq_supervised_qwen_cpu import check_expected
    from scripts.prepare_dq_pilot52_visual import read, require
    from src.tfg_phase0 import dialogue_text_blocks as blocks

    expected = read(packet / "expected.json")
    check_expected(expected)
    prior = read(packet / "result.json")["result"]
    telemetry = read(packet / "worker-cpu.json")
    require(expected["ground_truth_used"] is False and expected["component"] == "qwen"
            and expected["stage"] == "E0" and expected["input"]["request"]["variant"] == blocks.CARTOGRAPHIC
            and prior["prompt_sha256"] == expected["input"]["prompt_sha256"]
            and telemetry["inferences"] == 1 and telemetry["possible_truncation"] is False
            and telemetry["device"] == "cpu", "Referencia CPU de Qwen E0 divergente")
    return expected["input"], prior["raw_output"], telemetry


def compare_qwen_e0(torch, model, tokenizer, packet, trace):
    from transformers import StoppingCriteria, StoppingCriteriaList
    from scripts.dq_pilot32_e0_contract import GEN
    from scripts.prepare_dq_pilot52_visual import require
    from scripts.run_dq_pilot32_qwen_e0_worker import tokenize
    from scripts.run_dq_qwen_cpu_worker import GENERATION_KEYS
    from src.tfg_phase0 import qwen_cartographic_blocks as block_runtime

    inp, cpu_raw, archived = checked_qwen_e0(packet)
    cfg = block_runtime.generation_config(GEN, inp)
    inputs, size = tokenize(tokenizer, dict(prompt=inp["prompt"], generation=cfg))
    require(size == archived["input_tokens"], "Tokenización de Qwen E0 distinta de CPU")
    inputs = inputs.to("cuda:0")
    first = None

    class FirstToken(StoppingCriteria):
        def __call__(self, input_ids, scores, **kwargs):
            nonlocal first
            if first is None:
                torch.cuda.synchronize()
                first = monotonic()
                trace("first_token")
            return False

    kwargs = {key: cfg[key] for key in GENERATION_KEYS}
    kwargs["stopping_criteria"] = StoppingCriteriaList([FirstToken()])
    trace("prefill_start", input_tokens=size)
    start = monotonic()
    with torch.inference_mode():
        generated = model.generate(**inputs, **kwargs)
        torch.cuda.synchronize()
    elapsed = monotonic() - start
    completion = generated[0, size:].tolist()
    raw = tokenizer.decode(completion, skip_special_tokens=True, clean_up_tokenization_spaces=False)
    telemetry = block_runtime.completion_telemetry(completion, eos_ids=cfg["eos_token_id"], limit=cfg["max_new_tokens"])
    trace("generation_finished", same_raw=raw == cpu_raw, input_tokens=size, generated_tokens=len(completion),
          generation_seconds=elapsed, ttft_seconds=first - start if first is not None else None)
    require(raw == cpu_raw and first is not None and telemetry["possible_truncation"] is False,
            "Salida o terminación Qwen E0 distinta de la referencia CPU")
    return dict(qwen_e0_equal=True, input_tokens=size, cpu_generation_ms=archived["inference_ms"],
                generation_seconds=elapsed, ttft_seconds=first - start, output_tokens=len(completion),
                forwards=None, generations=1)


def qwen_ats_probe(checkpoint, trace, *, e0=None, execute=None):
    import gc
    import torch
    from transformers import AutoTokenizer, GenerationConfig
    from run_qwen3_gb10_load_worker import checkpoint_layout, construct_meta, snapshot_shards, validate_meta
    from scripts.dq_gb10_verified_shards import verified_shards
    from scripts.dq_pilot32_e0_contract import MODEL
    from scripts.prepare_dq_pilot52_visual import require
    from scripts.qwen_snapshot_verification import verify_qwen_snapshot

    torch.set_num_threads(8)
    torch.set_num_interop_threads(1)
    trace("checkpoint_verify_start")
    integrity = verify_qwen_snapshot(checkpoint)
    require(integrity["manifest_sha256"] == MODEL["artifact_manifest_sha256"], "Checkpoint original no verificado")
    trace("checkpoint_verify_done", checkpoint_sha256=integrity["manifest_sha256"])
    with verified_shards(checkpoint, snapshot_shards(checkpoint), probe_only=True) as shards, ExitStack() as mappings:
        layout = checkpoint_layout(checkpoint, shards)
        model = construct_meta(torch, checkpoint)
        validate_meta(model, layout)
        tokenizer = AutoTokenizer.from_pretrained(checkpoint, local_files_only=True)
        check_gb10(torch, trace)
        torch.cuda.reset_peak_memory_stats()

        owners = []
        weights_bytes = 0
        unaligned_16 = 0
        baseline_bytes = torch.cuda.memory_allocated()
        started = monotonic()
        try:
            for filename, shard in shards.items():
                shard.check()
                base = read_only_mapping(mappings, shard.stream.fileno(), shard.info[2])
                for name, shape, offset, length in layout[filename]:
                    alias, owner = cuda_alias(torch, base + offset, shape)
                    owners.append(owner)
                    require(alias.data_ptr() == base + offset and alias.dtype == torch.bfloat16 and alias.is_cuda,
                            "PyTorch materializó un peso original")
                    parent, _, leaf = name.rpartition(".")
                    model.get_submodule(parent).register_parameter(leaf, torch.nn.Parameter(alias, requires_grad=False))
                    del alias
                    weights_bytes += length
                    unaligned_16 += (base + offset) % 16 != 0
                shard.check()
                trace("shard_mapped", shard=filename, tensors=len(owners), weights_bytes=weights_bytes)
            require(torch.cuda.memory_allocated() == baseline_bytes, "Asignaciones CUDA al instalar los pesos")
            rope = model.model.rotary_emb
            inv_freq, rope.attention_scaling = rope.compute_default_rope_parameters(model.config, device="cuda:0")
            rope.inv_freq = inv_freq
            rope.original_inv_freq = inv_freq.clone()
            del inv_freq, rope
            load_seconds = monotonic() - started
            trace("weights_mapped", tensors=len(owners), weights_bytes=weights_bytes,
                  cuda_weight_allocator_delta=0, unaligned_16=unaligned_16, load_seconds=load_seconds)
            if execute is not None:
                model.generation_config = GenerationConfig.from_pretrained(checkpoint, local_files_only=True)
                results = execute(torch, model, tokenizer, trace)
            elif e0:
                model.generation_config = GenerationConfig.from_pretrained(checkpoint, local_files_only=True)
                results = compare_qwen_e0(torch, model, tokenizer, e0, trace)
            else:
                ids = tokenizer("Estoy en una plaza. Veo un edificio de ladrillo y varios árboles.",
                                return_tensors="pt", add_special_tokens=False)["input_ids"].to("cuda")
                trace("prefill_start", input_tokens=ids.shape[-1])
                start = monotonic()
                with torch.inference_mode():
                    logits = model(input_ids=ids, use_cache=False, logits_to_keep=1).logits
                    torch.cuda.synchronize()
                    prefill_seconds = monotonic() - start
                    require(torch.isfinite(logits).all().item(), "Logits no finitos en Qwen ATS")
                    top_id = int(logits.argmax(dim=-1).item())
                input_tokens = ids.shape[-1]
                del logits, ids
                peak = torch.cuda.max_memory_allocated()
                trace("prefill_done", input_tokens=input_tokens, prefill_seconds=prefill_seconds, top_token_id=top_id)
                results = dict(input_tokens=input_tokens, first_argmax_token_id=top_id,
                               prefill_seconds=prefill_seconds, forwards=1, generations=0)
            peak = torch.cuda.max_memory_allocated()
        finally:
            torch.cuda.synchronize()
            del model
            gc.collect()
        require(all(owner[-1] == [True] for owner in owners), "Referencias a pesos activas al desmontar shards")
        for shard in shards.values():
            shard.check()
    residual = torch.cuda.memory_allocated()
    trace("references_released", cuda_allocated_in_process=residual)
    return dict(checkpoint_sha256=integrity["manifest_sha256"], tensors=len(owners), weights_bytes=weights_bytes,
                cuda_weight_allocator_delta=0, unaligned_16=unaligned_16, cuda_peak_allocated=peak,
                cuda_allocated_in_process_after_unmap=residual, load_seconds=load_seconds, **results)



def forward(torch, weight, tokens):
    with torch.inference_mode():
        projected = torch.nn.functional.linear(tokens, weight)
        heads = projected.reshape(1, 32, 12, 64).transpose(1, 2)
        attended = torch.nn.functional.scaled_dot_product_attention(heads, heads, heads, is_causal=True)
        torch.cuda.synchronize()
    return projected, attended


def tiny_ats_probe(output, trace):
    import torch
    from scripts.prepare_dq_pilot52_visual import require

    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    check_gb10(torch, trace)

    base = ((torch.arange(SIDE**2) % 29 - 14) / 256).to(torch.bfloat16).reshape(SIDE, SIDE)
    payload = base.view(torch.uint16).numpy().tobytes()
    path = output / "fixture.bf16"
    path.write_bytes(payload)
    tokens = ((torch.arange(32 * SIDE, device="cuda") % 31 - 15) / 128).to(torch.bfloat16).reshape(32, SIDE)
    baseline = base.to("cuda")
    projected, attended = forward(torch, baseline, tokens)
    del baseline
    torch.cuda.empty_cache()
    trace("copied_baseline_done")

    with path.open("rb") as source, ExitStack() as mappings:
        address = read_only_mapping(mappings, source.fileno(), len(payload))
        before = torch.cuda.memory_allocated()
        alias, owner = cuda_alias(torch, address, (SIDE, SIDE))
        try:
            require(alias.data_ptr() == address and alias.dtype == torch.bfloat16 and alias.is_cuda
                    and torch.cuda.memory_allocated() == before, "PyTorch materializó el alias ATS")
            trace("alias_no_allocation", alias_bytes=len(pages), cuda_allocator_delta=0)
            start = monotonic()
            actual, actual_sdpa = forward(torch, alias, tokens)
            elapsed = monotonic() - start
            require(torch.equal(projected, actual) and torch.equal(attended, actual_sdpa),
                    "Divergencia BF16 en lineal o SDPA")
            del actual, actual_sdpa
            trace("alias_forward_done", elapsed_seconds=elapsed)
        finally:
            del alias
        require(owner[-1] == [True], "El tensor ATS no se liberó antes de desmontar sus páginas")
    del tokens, projected, attended
    torch.cuda.empty_cache()
    torch.cuda.synchronize()
    allocated = torch.cuda.memory_allocated()
    require(path.read_bytes() == payload, "La sonda alteró su entrada")
    trace("references_released", cuda_allocated=allocated)
    return dict(alias_bytes=len(payload), cuda_allocator_delta=0, linear_equal=True, sdpa_equal=True,
                forwards=2, generations=0, cuda_allocated_after_release=allocated)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("prepare", "run-authorized", "reconcile", "worker"))
    parser.add_argument("--runtime", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--authority")
    parser.add_argument("--checkpoint", type=Path)
    parser.add_argument("--dq-packet", type=Path)
    parser.add_argument("--dq-serial-vision", action="store_true")
    parser.add_argument("--vlm-packet", type=Path)
    parser.add_argument("--vlm-joint", action="store_true")
    parser.add_argument("--visual-pilot", type=Path)
    parser.add_argument("--visual-geometry", type=Path)
    parser.add_argument("--qwen-e0", type=Path)
    parser.add_argument("--qwen-f53", type=Path)
    parser.add_argument("--f53-static-cache", action="store_true", help="Sella caché KV estática local para F5.3")
    parser.add_argument("--decoder-root", type=Path)
    args = parser.parse_args()
    if args.f53_static_cache and (args.action != "prepare" or args.qwen_f53 is None):
        parser.error("--f53-static-cache requiere prepare --qwen-f53")
    runtime, root = args.runtime.resolve(strict=True), args.output.resolve()
    sys.path.insert(0, str(runtime))
    sys.path.append(str(SOURCE.parent))

    from research import dq_pilot56_host as host, dq_pilot56_isolation as isolation
    from research.dq_pilot53_supervisor import POLICY_SHA256, VisualSupervisor, _owned, check_authorization
    from research.dq_pilot_stage_lease_v1 import LEASE_CODE, StageLease
    from scripts.prepare_dq_pilot52_visual import digest, file_digest, native_bytes, publish, read, require

    require(Path(sys.prefix) == host.PYTHON.parent.parent and runtime == host.ROOT, "Entorno DQ56 divergente")

    def assets(checkpoint, packet, vlm, e0, f53=None, decoder=None, joint=False, pilot=None, geometry=None):
        paths = {
            "probe": SOURCE, "host": host.HOST_CODE, "isolation": isolation.CODE, "lease": LEASE_CODE,
            "supervisor": runtime / "research/dq_pilot53_supervisor.py",
        }
        if checkpoint is not None or packet is not None or vlm is not None:
            paths.update({"qwen_loader": SOURCE.with_name("run_qwen3_gb10_load_worker.py"),
                          "staging_reader": SOURCE.with_name("probe_qwen3_safetensors_dropbehind.py"),
                          "checkpoint_contract": runtime / "scripts/dq_pilot32_e0_contract.py",
                          "checkpoint_verifier": runtime / "scripts/qwen_snapshot_verification.py",
                          "checkpoint_shard_lease": runtime / "scripts/dq_gb10_verified_shards.py",
                          })
        if checkpoint is not None:
            paths.update({"qwen_config": checkpoint / "config.json",
                          "qwen_index": checkpoint / "model.safetensors.index.json"})
        if packet is not None:
            paths.update({"dq_backend": runtime / "research/dq_pilot_gb10_runtime_v1.py",
                          "dq_termination_evidence": runtime / "src/tfg_phase0/dq_flexible_abstention.py",
                          "dq_question_stop": runtime / "research/dq_pilot_question_stop.py",
                          "dq_runtime_contract": runtime / "research/dq_pilot_runtime_manifest_v2.py",
                          "dq_phase_trace": runtime / "src/tfg_phase0/dialogue_vpr_phase_trace.py",
                          "dq_probe": SOURCE.with_name("dq_gb10_ats_q1.py"),
                          "dq_patch": SOURCE.with_name("dialogue_dq_ats_cuda.patch"),
                          "dq_request": packet / "request.json", "dq_panel": packet / "panel.json",
                          "dq_runtime": packet / "runtime.json",
                          "dq_historical_plan": packet / "plan.pending.json"})
        if e0 is not None:
            checked_qwen_e0(e0)
            paths.update({f"qwen_cpu_{file}": e0 / file
                          for file in ("expected.json", "result.json", "worker-cpu.json")})
            paths.update({"qwen_tokenizer_path": runtime / "scripts/run_dq_pilot32_qwen_e0_worker.py",
                          "qwen_cpu_contract": runtime / "scripts/run_dq_qwen_cpu_worker.py"})
            paths.update({f"qwen_ref_{file.name}": file for file in checkpoint.glob("*.json")})
        if f53 is not None:
            from qwen_gb10_ats_text import DECODER_CODE, decoder_assets, f53_reference
            _, _, _, historical_key = f53_reference(f53)
            require(decoder is not None and decoder_assets(decoder), "Falta el decodificador F5.3 sellado")
            paths.update({"qwen_ats_text": SOURCE.with_name("qwen_gb10_ats_text.py"),
                          "host_close_monitor": SOURCE.with_name("dq56_host_close.py"),
                          "qwen_decoder": DECODER_CODE,
                          "qwen_compact_contract": DECODER_CODE.parent.parent / "src/tfg_phase0/compact_osm_extraction.py",
                          "qwen_reference": f53 / "pending.json",
                          "qwen_reference_native": f53 / "execution/result.json",
                          "qwen_reference_cpu": f53 / "execution/worker-cpu.json",
                          "qwen_reference_decision": f53 / "state" / historical_key / "decision.json"})
            paths.update({f"qwen_f53_{file.name}": file for file in checkpoint.glob("*.json")})
        if joint:
            from qwen_vl_gb10_ats_joint import CACHE, INPUTS, QUALITY_CODE, RUNNER, VISUAL_ROOT, reference
            vlm_checkpoint, _, key = reference(vlm)
            paths.update({"vlm_joint": SOURCE.with_name("qwen_vl_gb10_ats_joint.py"),
                          "vlm_probe": SOURCE.with_name("qwen_vl_gb10_ats_gate.py"),
                          "ats_mapper": SOURCE.with_name("dq_gb10_ats_q1.py"),
                          "vlm_quality_code": QUALITY_CODE, "vlm_runner": RUNNER, "vlm_cache": CACHE,
                          "vlm_parallelism": runtime / "scripts/qwen_cpu_parallelism.py",
                          "vlm_reference": vlm / "out/run.json", "vlm_pending": vlm / "pending.json",
                          "vlm_reference_decision": vlm / "state" / key / "decision.json"})
            paths.update({f"vlm_input_{name}": vlm / "inputs" / name for name in INPUTS})
            paths.update({f"vlm_module_{p.name}": p for p in
                          (VISUAL_ROOT / "src/tfg_phase0").glob("*.py")})
            paths.update({f"vlm_{file.name}": file for file in vlm_checkpoint.iterdir()
                          if file.suffix in (".json", ".txt")})
        elif vlm is not None:
            from qwen_vl_gb10_ats_gate import QUALITY_CODE, checked_gate
            photo, vlm_checkpoint, _, _ = checked_gate(vlm)
            paths.update({"vlm_probe": SOURCE.with_name("qwen_vl_gb10_ats_gate.py"),
                          "ats_mapper": SOURCE.with_name("dq_gb10_ats_q1.py"),
                          "vlm_quality_code": QUALITY_CODE, "vlm_photo": photo,
                          "vlm_reference": vlm / "out/run.json", "vlm_pending": vlm / "pending.json",
                          "vlm_policy": vlm / "inputs/quality-policy.json"})
            paths.update({f"vlm_{file.name}": file for file in vlm_checkpoint.glob("*.json")})
        if pilot is not None:
            from qwen_vl_gb10_ats_multiview import sealed_inputs
            *_, files, _ = sealed_inputs(vlm, pilot, geometry)
            paths.update({"vlm_multiview": SOURCE.with_name("qwen_vl_gb10_ats_multiview.py"), **files})
        return {key: file_digest(value.read_bytes()) for key, value in paths.items()}

    def build(expected, *, files, image_id):
        qwen = expected.get("checkpoint") is not None
        dq = expected.get("dq_packet") is not None
        vlm = expected.get("vlm_packet") is not None
        joint = expected.get("vlm_joint", False)
        e0 = expected.get("qwen_e0") is not None
        f53 = expected.get("qwen_f53") is not None
        require(not (e0 and f53) and (not (e0 or f53) or qwen), "Qwen requiere el checkpoint original y un solo contrato")
        static_cache = expected.get("f53_static_cache")
        if static_cache is not None:
            from qwen_gb10_ats_text import f53_reference, f53_static_cache_spec

            require(f53, "La caché estática sólo está admitida para F5.3")
            reference, _, receipt, _ = f53_reference(Path(expected["qwen_f53"]))
            require(static_cache == f53_static_cache_spec(receipt["input_tokens"],
                                                         reference["input"]["generation"]["max_new_tokens"]),
                    "Capacidad de caché divergente del paquete CPU")
        multi = expected.get("visual_pilot") is not None
        component = ("gb10_ats_vlm_multiview" if multi else "gb10_ats_vlm_joint" if joint else "gb10_ats_vlm_gate" if vlm else "gb10_ats_dq_q1" if dq else
                     "gb10_ats_qwen3" if qwen else "gb10_ats_fixture")
        require(image_id is None and expected["component"] == component and sum((qwen, dq, vlm)) <= 1,
                "Sonda incorrecta")
        worker_env = host.ENV
        if joint:
            from scripts.qwen_cpu_parallelism import PARALLELISM
            worker_env = {**host.ENV, **PARALLELISM["env"]}
        return {**expected, "operation_sha256": digest(expected), "files": files, "image_id": None,
                **({"worker_env": worker_env} if joint else {}),
                "policy_sha256": POLICY_SHA256, "timeout_seconds": 480 if f53 or joint else 300 if dq or vlm else QWEN_TIMEOUT if qwen else TIMEOUT,
                "maximum_launches": 1, "retries": 0,
                "model": ("Qwen3-VL-8B/BF16/SDPA" if vlm else "DQ-Pilot/BF16/SDPA" if dq else
                          "Qwen3-8B/BF16/SDPA" if qwen else "synthetic_BF16"),
                "cgroup_memory_max": QWEN_MEMORY_MAX if qwen or dq or vlm else MEMORY_MAX,
                "forwards": None if dq or vlm or e0 or f53 else 1 if qwen else 2, "generations": 12 if multi else 3 if joint else int(dq or vlm or e0 or f53), "torch": version("torch")}

    if args.action == "prepare":
        op = str(uuid4())
        checkpoint = args.checkpoint.absolute() if args.checkpoint else None
        packet = args.dq_packet.resolve(strict=True) if args.dq_packet else None
        require(not args.dq_serial_vision or packet is not None, "La visión secuencial requiere el paquete DQ")
        vlm = args.vlm_packet.resolve(strict=True) if args.vlm_packet else None
        joint = args.vlm_joint
        pilot = args.visual_pilot.resolve(strict=True) if args.visual_pilot else None
        geometry = args.visual_geometry.resolve(strict=True) if args.visual_geometry else None
        require((pilot is None and geometry is None) or (joint and pilot is not None and geometry is not None),
                "Falta el plan multivista o su filtro geométrico archivado")
        require(not joint or vlm is not None, "Falta el worker conjunto CPU archivado")
        expected = dict(mode="real", operation_id=op, session_id=f"ats-probe-{op}", stage="load",
                        component=("gb10_ats_vlm_multiview" if pilot else "gb10_ats_vlm_joint" if joint else "gb10_ats_vlm_gate" if vlm else "gb10_ats_dq_q1" if packet else
                                   "gb10_ats_qwen3" if checkpoint else "gb10_ats_fixture"),
                        ground_truth_used=False)
        if checkpoint:
            from scripts.dq_pilot32_e0_contract import verify_snapshot
            verify_snapshot(checkpoint, full=False)
            expected["checkpoint"] = str(checkpoint)
        if packet:
            from dq_gb10_ats_q1 import checked_packet
            _, fingerprint, _ = checked_packet(packet)
            expected.update(dq_packet=str(packet), dq_request_sha256=fingerprint, stage="Q1")
            if args.dq_serial_vision:
                expected["dq_serial_vision"] = True
        if joint:
            expected.update(vlm_packet=str(vlm), vlm_joint=True, stage="gate_and_claims")
        elif vlm:
            from qwen_vl_gb10_ats_gate import checked_gate
            checked_gate(vlm)
            expected.update(vlm_packet=str(vlm), stage="gate")
        e0 = args.qwen_e0.resolve(strict=True) if args.qwen_e0 else None
        if e0:
            require(checkpoint is not None, "Falta Qwen3-8B original para el par E0")
            checked_qwen_e0(e0)
            expected.update(qwen_e0=str(e0), stage="E0")
        f53 = args.qwen_f53.resolve(strict=True) if args.qwen_f53 else None
        decoder = args.decoder_root.resolve(strict=True) if args.decoder_root else None
        if f53:
            require(checkpoint is not None and decoder is not None, "Faltan checkpoint o decodificador F5.3")
            expected.update(qwen_f53=str(f53), decoder_root=str(decoder), stage="F5.3")
            if args.f53_static_cache:
                from qwen_gb10_ats_text import f53_reference, f53_static_cache_spec

                reference, _, receipt, _ = f53_reference(f53)
                expected["f53_static_cache"] = f53_static_cache_spec(
                    receipt["input_tokens"], reference["input"]["generation"]["max_new_tokens"])
        if pilot:
            expected.update(visual_pilot=str(pilot), visual_geometry=str(geometry), stage="multiview")
        plan = build(expected, files=assets(checkpoint, packet, vlm, e0, f53, decoder, joint, pilot, geometry), image_id=None)
        root.mkdir(mode=0o700)
        publish(root / "expected.json", native_bytes(expected))
        publish(root / "plan.json", native_bytes({"plan": plan, "sha256": digest(plan)}))
        print(op, digest(plan))
        return

    lease = StageLease.for_host()
    expected = read(root / "expected.json")
    envelope = read(root / "plan.json")
    plan = envelope["plan"]
    checkpoint = Path(expected["checkpoint"]) if "checkpoint" in expected else None
    packet = Path(expected["dq_packet"]) if "dq_packet" in expected else None
    vlm = Path(expected["vlm_packet"]) if "vlm_packet" in expected else None
    e0 = Path(expected["qwen_e0"]) if "qwen_e0" in expected else None

    joint = expected.get("vlm_joint", False)
    pilot = Path(expected["visual_pilot"]) if "visual_pilot" in expected else None
    geometry = Path(expected["visual_geometry"]) if pilot else None
    f53 = Path(expected["qwen_f53"]) if "qwen_f53" in expected else None
    decoder = Path(expected["decoder_root"]) if "decoder_root" in expected else None

    def verify():
        require(envelope["sha256"] == digest(plan) and plan == build(expected, files=assets(checkpoint, packet, vlm, e0, f53, decoder, joint, pilot, geometry), image_id=None),
                "Plan o fuentes de la sonda ATS divergentes")
        if packet:
            from dq_gb10_ats_q1 import checked_packet
            require(checked_packet(packet)[1] == expected["dq_request_sha256"], "Solicitud DQ1 distinta del sello")

    if args.action == "worker":
        verify()
        auth = read(root / "authorization.json")
        auth_sha = file_digest(native_bytes(auth))
        check_authorization(plan, auth, auth_sha, now=datetime.now(timezone.utc))
        armed = read(root / "dq56-control/armed")
        claim = read(lease.owner)
        group = host._cgroup(os.getpid())
        require(armed["operation_sha256"] == claim["operation_sha256"] == plan["operation_sha256"]
                and claim["authorization_sha256"] == auth_sha and claim["operation_id"] == plan["operation_id"]
                and armed["pid"] == os.getpid() and armed["cgroup_path"] == group
                and (Path("/sys/fs/cgroup") / group.lstrip("/") / "memory.max").read_text().strip() == str(plan["cgroup_memory_max"])
                and not host.monitored_ollama(root / "dq56-control/monitor.jsonl", plan["operation_sha256"]),
                "Operacion ATS sin identidad, aislamiento o guarda inicial")
        from scripts.qwen_snapshot_verification import phase_resources
        output = root / "execution"
        output.mkdir(mode=0o700)
        with (output / "phases.jsonl").open("xb", buffering=0) as stream:
            def trace(phase, **fields):
                stream.write(native_bytes({"phase": phase, "monotonic_ns": monotonic_ns(),
                                           "resources": phase_resources(), **fields}))

            if pilot:
                from qwen_vl_gb10_ats_multiview import compare_multiview
                proof = compare_multiview(vlm, pilot, geometry, output, runtime, trace)
            elif joint:
                from qwen_vl_gb10_ats_joint import compare_joint
                proof = compare_joint(vlm, output, runtime, trace)
            elif vlm:
                from qwen_vl_gb10_ats_gate import vlm_ats_gate
                proof = vlm_ats_gate(vlm, output, plan["operation_sha256"], trace)
            elif packet:
                from dq_gb10_ats_q1 import dq_ats_q1
                proof = dq_ats_q1(packet, output, plan["operation_sha256"], trace,
                                  sequential_vision=plan.get("dq_serial_vision", False))
            elif f53:
                from qwen_gb10_ats_text import compare_f53
                from src import tfg_phase0
                from qwen_gb10_ats_text import F53_SOURCE
                tfg_phase0.__path__.append(str(F53_SOURCE / "src/tfg_phase0"))
                proof = qwen_ats_probe(checkpoint, trace, execute=lambda torch, model, tokenizer, mark:
                                       compare_f53(torch, model, tokenizer, f53, decoder, mark,
                                                   static_cache=plan.get("f53_static_cache")))
            elif checkpoint:
                proof = qwen_ats_probe(checkpoint, trace, e0=e0)
            else:
                proof = tiny_ats_probe(output, trace)
        publish(output / "receipt.json", native_bytes({
            **proof, "identity": armed, "plan_sha256": digest(plan),
            "phase_sha256": file_digest((output / "phases.jsonl").read_bytes()),
        }))
        return

    if f53:
        from dq56_host_close import ClosingHostPort
    else:
        ClosingHostPort = host.GB10HostPort

    class Port(ClosingHostPort):
        def verify_packet(self):
            verify()

        def start(self, approved_plan):
            self.verify_packet()
            owner = read(lease.owner)
            require(approved_plan == plan and owner["operation_sha256"] == plan["operation_sha256"]
                    and owner["operation_id"] == plan["operation_id"]
                    and host._unit(self.unit)["LoadState"] == "not-found"
                    and not host.ollama_models() and not host._cuda_pids() and host._other_pipeline_absent(),
                    "La ventana de recursos o StageLease cambió")
            self.control.mkdir(mode=0o700)
            host.command(
                "systemd-run", "--user", "--quiet", "--service-type=exec", "--remain-after-exit",
                "--expand-environment=no", "--unit=" + self.unit, "--description=" + self.label,
                "--working-directory=" + str(runtime), "--property=KillMode=control-group",
                "--property=TimeoutStopSec=10s", "--property=Restart=no", "--property=UMask=0077",
                "--property=RuntimeMaxSec=" + str(plan["timeout_seconds"]),
                "--property=MemoryMax=" + str(plan["cgroup_memory_max"]),
                *isolation.PROPERTIES, "--property=StandardInput=null", "--property=StandardError=inherit",
                "--property=StandardOutput=append:" + str(self.control / "worker.log"),
                "--property=UnsetEnvironment=PYTHONPATH PYTHONHOME CUDA_VISIBLE_DEVICES",
                *(f"--setenv={k}={v}" for k, v in plan.get("worker_env", host.ENV).items()), "--",
                *isolation.launch(self.python, self.control / "armed", SOURCE, "worker",
                                  "--runtime", runtime, "--output", root),
            )
            row = host._unit(self.unit)
            identity = dict(unit=self.unit, invocation_id=row["InvocationID"], pid=int(row["MainPID"]),
                            cgroup_path=row["ControlGroup"], operation_sha256=plan["operation_sha256"])
            _owned(plan, identity)
            require(self._ours(identity)["ActiveState"] == "active"
                    and host._cgroup(identity["pid"]) == identity["cgroup_path"], "Cgroup ATS divergente")
            return identity

    class Supervisor(VisualSupervisor):
        build_plan = staticmethod(build)
        modes = ("real",)

        @staticmethod
        def _terminal(expected, verdict, observed, output):
            status, stop = verdict["status"], verdict["stop_reason"]
            proof_sha = None
            if status == "SUCCEEDED":
                try:
                    proof = read(output / "receipt.json")
                    require(observed["policy_compliant"] and observed["resource_release_verified"]
                            and observed["dq_post_exit"]["cgroup_state"] == "removed"
                            and proof["identity"] == read(root / "dq56-control/armed")
                            and proof["plan_sha256"] == digest(plan) and proof["forwards"] == plan["forwards"]
                            and proof["generations"] == plan["generations"]
                            and (e0 is None or proof["qwen_e0_equal"] is True)
                            and (f53 is None or (proof["stop_reason"] == "eos"
                                 and proof.get("static_cache") == plan.get("f53_static_cache")))
                            and (proof["tensors"] == 750 and proof["cuda_weight_allocator_delta"] == 0
                                 and proof["gate_equal"] is True and proof["claims_equal"] is True
                                 and ((len(proof["views"]) == 4 and all(
                                     view["run_sha256"] == file_digest((output / f"rank-{view['rank']:02d}" / "run.json").read_bytes())
                                     and view["photo_sha256"] == plan["files"][f"photo_{view['rank']}"]
                                     for view in proof["views"])) if pilot else
                                     proof["photo_sha256"] == plan["files"]["vlm_input_photo.jpg"]
                                     and proof["run_sha256"] == file_digest((output / "run.json").read_bytes()))
                                 if joint else proof["tensors"] == 750 and proof["cuda_weight_allocator_delta"] == 0
                                 and proof["gate_equal"] is True and proof["photo_sha256"] == plan["files"]["vlm_photo"]
                                 and proof["vlm_phase_sha256"] == file_digest((output / "phase-resources.jsonl").read_bytes())
                                 if vlm else proof["tensors"] == 729 and proof["cuda_weight_allocator_delta"] == 0
                                 and proof["request_sha256"] == expected["dq_request_sha256"]
                                 and proof["sequential_vision"] == plan.get("dq_serial_vision", False)
                                 and proof["first_token_ms"] is not None
                                 and proof["question_sha256"] == file_digest((output / "question.json").read_bytes())
                                 and proof["dq_phase_sha256"] == file_digest((output / "phase-resources.jsonl").read_bytes())
                                 if packet else proof["tensors"] == 399 and proof["cuda_weight_allocator_delta"] == 0
                                 if checkpoint else proof["linear_equal"] is True and proof["sdpa_equal"] is True)
                            and proof["phase_sha256"] == file_digest((output / "phases.jsonl").read_bytes()),
                            "Recibo ATS no verificable")
                    proof_sha = file_digest((output / "receipt.json").read_bytes())
                except (OSError, ValueError, TypeError, KeyError):
                    status, stop = "FAILED", "ats_receipt_or_release_unverified"
            return dict(contract_version="atlas-gb10-ats-probe-terminal/v1", operation_id=expected["operation_id"],
                        operation_sha256=digest(expected), status=status, stop_reason=stop,
                        release_verified=observed["resource_release_verified"], receipt_sha256=proof_sha)

    verify()
    port = Port(plan=plan, packet=root, checkpoint=None, control=root / "dq56-control",
                output=root / "execution", fetch_expected=lambda: read(root / "expected.json"), lease=lease)
    supervisor = Supervisor(state=root / "state", inbox=root / "inbox", lease=lease, worker=port)
    if args.action == "reconcile":
        terminal = supervisor.reconcile(expected, output=port.output)
    else:
        require(args.authority and not (root / "authorization.json").exists(), "Delegación ausente o ya consumida")
        auth = dict(contract_version="atlas-dq53-operator-approval-v1", operation_sha256=digest(expected),
                    plan_sha256=digest(plan), expires_at=(datetime.now(timezone.utc) + timedelta(minutes=15)).isoformat(),
                    mode="real", maximum_launches=1, approved=True)
        publish(root / "delegation.json", native_bytes({"source": args.authority, "plan_sha256": digest(plan), "retries": 0}))
        publish(root / "authorization.json", native_bytes(auth))
        terminal = supervisor.run(expected, plan, authorization=auth, approved_sha256=file_digest(native_bytes(auth)),
                                  output=port.output)
    print(native_bytes(terminal).decode(), end="")
    return int(terminal["status"] != "SUCCEEDED")


if __name__ == "__main__":
    raise SystemExit(main())
