"""Materialización Qwen3-8B BF16 en destino, con un búfer fijo y lectura posicional."""

import argparse
import ctypes
import json
import math
import os
from pathlib import Path
import sys
from time import monotonic, monotonic_ns

from probe_qwen3_safetensors_dropbehind import BLOCK_BYTES, RWF_DONTCACHE, read_exact


def bind_runtime(runtime):
    sys.path.insert(0, str(runtime))


def block_prefill_mlp(module, torch, *, tokens=512):
    original = module.forward

    def forward(hidden_states):
        if (not torch.is_inference_mode_enabled() or hidden_states.dtype != torch.bfloat16
                or hidden_states.shape[-2] <= tokens):
            return original(hidden_states)
        result = torch.empty_like(hidden_states)
        for start in range(0, hidden_states.shape[-2], tokens):
            end = start + tokens
            result[..., start:end, :].copy_(original(hidden_states[..., start:end, :]))
        return result

    module.forward = forward


def checkpoint_layout(checkpoint, shards):
    """Verifica las cabeceras y la cobertura exacta del índice oficial."""
    from scripts.prepare_dq_pilot52_visual import read, require

    index = read(checkpoint / "model.safetensors.index.json")
    layout = {}
    names = {}
    for name, shard in shards.items():
        shard.check()
        fd = shard.stream.fileno()
        prefix = bytearray(8)
        read_exact(fd, memoryview(prefix), 0, RWF_DONTCACHE)
        length = int.from_bytes(prefix, "little")
        require(0 < length < BLOCK_BYTES, "cabecera safetensors fuera del presupuesto")
        header = bytearray(length)
        read_exact(fd, memoryview(header), len(prefix), RWF_DONTCACHE)
        data_start = len(prefix) + length
        entries = json.loads(header, object_pairs_hook=unique_object)
        entries.pop("__metadata__", None)
        cursor = 0
        ordered = []
        for tensor, entry in sorted(entries.items(), key=lambda row: row[1]["data_offsets"][0]):
            start, end = entry["data_offsets"]
            shape = tuple(entry["shape"])
            require(tensor not in names and entry["dtype"] == "BF16"
                    and all(type(dim) is int and dim > 0 for dim in shape)
                    and start == cursor and end - start == 2 * math.prod(shape),
                    f"tensor BF16 inválido en {name}")
            ordered.append((tensor, shape, data_start + start, end - start))
            names[tensor] = name
            cursor = end
        require(data_start + cursor == shard.info[2], "tamaño del shard fuera de la cabecera")
        layout[name] = ordered
    require(names == index["weight_map"] and sum(item[3] for rows in layout.values() for item in rows)
            == index["metadata"]["total_size"], "índice de pesos incompleto o divergente")
    return layout


def unique_object(items):
    result = {}
    for key, value in items:
        if key in result:
            raise ValueError("clave repetida en safetensors")
        result[key] = value
    return result


def snapshot_shards(checkpoint):
    from scripts.prepare_dq_pilot52_visual import read

    index = read(checkpoint / "model.safetensors.index.json")
    names = sorted(set(index["weight_map"].values()))
    if len(names) != 5 or any(Path(name).name != name or not name.endswith(".safetensors") for name in names):
        raise ValueError("conjunto de shards Qwen3-8B inesperado")
    return {"shards": [{"filename": name, "size_bytes": (checkpoint / name).stat().st_size} for name in names]}


def construct_meta(torch, checkpoint):
    from transformers import Qwen3Config, Qwen3ForCausalLM

    config = Qwen3Config.from_pretrained(checkpoint, local_files_only=True)
    if config.tie_word_embeddings or config.rope_parameters["rope_type"] != "default":
        raise ValueError("configuración Qwen3-8B incompatible con la materialización")
    config._attn_implementation = "sdpa"
    config.dtype = torch.bfloat16
    with torch.device("meta"):
        return Qwen3ForCausalLM(config).eval()


def validate_meta(model, layout):
    indexed = {name: shape for rows in layout.values() for name, shape, _, _ in rows}
    expected = {name: tuple(param.shape) for name, param in model.named_parameters() if param.is_meta}
    if indexed != expected or expected.keys() != dict(model.named_parameters()).keys():
        raise ValueError("formas o parámetros Qwen3 divergen del índice")
    if set(dict(model.named_buffers())) != {"model.rotary_emb.inv_freq", "model.rotary_emb.original_inv_freq"}:
        raise ValueError("buffers de arquitectura Qwen3 inesperados")


def materialize(torch, model, shards, layout, trace):
    # El descriptor leído, la vista ctypes y H2D comparten este único búfer de staging.
    staging = torch.empty(BLOCK_BYTES, dtype=torch.uint8, pin_memory=True, device="cpu")
    area = (ctypes.c_ubyte * BLOCK_BYTES).from_address(staging.data_ptr())
    scratch = memoryview(area).cast("B")
    count = total = 0
    for filename, shard in shards.items():
        trace("shard_start", shard=filename, tensors=count, weights_bytes=total)
        for name, shape, offset, length in layout[filename]:
            shard.check()
            target = torch.empty(shape, dtype=torch.bfloat16, device="cuda:0")
            raw = target.reshape(-1).view(torch.uint8)
            for block in range(0, length, BLOCK_BYTES):
                shard.check_lease()
                used = min(BLOCK_BYTES, length - block)
                read_exact(shard.stream.fileno(), scratch[:used], offset + block, RWF_DONTCACHE)
                raw[block:block + used].copy_(staging[:used], non_blocking=False)
                if block == 0 or block + used == length:
                    # Confirma los extremos de cada tensor sin una segunda copia de sus pesos.
                    width = min(32, used)
                    pos = 0 if block == 0 else used - width
                    if not torch.equal(raw[block + pos:block + pos + width].cpu(), staging[pos:pos + width]):
                        raise ValueError("la lectura de control del tensor diverge")
            parent, _, leaf = name.rpartition(".")
            model.get_submodule(parent).register_parameter(leaf, torch.nn.Parameter(target, requires_grad=False))
            count += 1
            total += length
        shard.check()
        trace("shard_done", shard=filename, tensors=count, weights_bytes=total)
    rope = model.model.rotary_emb
    inv_freq, rope.attention_scaling = rope.compute_default_rope_parameters(model.config, device="cuda:0")
    rope.inv_freq = inv_freq
    rope.original_inv_freq = inv_freq.clone()
    if any(p.device.type != "cuda" or p.dtype != torch.bfloat16 for p in model.parameters()):
        raise ValueError("pesos fuera del destino CUDA BF16")
    if any(b.device.type != "cuda" or b.dtype != torch.float32 for b in model.buffers()):
        raise ValueError("buffers RoPE fuera del destino CUDA FP32")
    torch.cuda.synchronize()
    return count, total


def validate_armed_operation(lease, root, plan, authorization):
    from research.dq_pilot56_host import monitored_ollama
    from scripts.prepare_dq_pilot52_visual import file_digest, native_bytes, read, require

    identity = read(root / "dq56-control/armed")
    claim = read(lease / "owner.json")
    path = next(line[3:] for line in Path("/proc/self/cgroup").read_text().splitlines() if line.startswith("0::"))
    require(identity["pid"] == os.getpid() and identity["cgroup_path"] == path
            and identity["operation_sha256"] == claim["operation_sha256"] == plan["operation_sha256"]
            and claim["operation_id"] == plan["operation_id"]
            and claim["authorization_sha256"] == file_digest(native_bytes(authorization))
            and not monitored_ollama(root / "dq56-control/monitor.jsonl", plan["operation_sha256"]),
            "identidad, autorización o primera muestra DQ56 divergente")
    cap = Path("/sys/fs/cgroup") / path.lstrip("/") / "memory.max"
    require(cap.read_text().strip() == str(32 * 1024**3), "límite de cgroup Qwen divergente")
    return identity


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runtime", type=Path, required=True)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--lease-root", type=Path, required=True)
    parser.add_argument("--validate-only", action="store_true")
    args = parser.parse_args()
    bind_runtime(args.runtime)

    from research.dq_pilot53_supervisor import check_authorization
    from scripts.dq_gb10_verified_shards import verified_shards
    from scripts.dq_pilot32_e0_contract import MODEL, verify_snapshot
    from scripts.prepare_dq_pilot52_visual import digest, file_digest, native_bytes, publish, read, require
    from scripts.qwen_snapshot_verification import phase_resources, verify_qwen_snapshot

    envelope = read(args.root / "plan.json")
    plan = envelope["plan"]
    require(envelope["plan_sha256"] == digest(plan) and file_digest(Path(__file__).read_bytes()) == plan["files"]["worker"]
            and plan["model"] == MODEL and plan["max_forwards"] == 0 and plan["max_generations"] == 0,
            "plan Qwen divergente")
    checkpoint = Path(plan["checkpoint"])
    verify_snapshot(checkpoint, full=False)
    require(file_digest((checkpoint / "config.json").read_bytes()) == plan["files"]["config"]
            and file_digest((checkpoint / "model.safetensors.index.json").read_bytes()) == plan["files"]["index"],
            "metadatos Qwen divergentes")
    with verified_shards(checkpoint, snapshot_shards(checkpoint), probe_only=True) as shards:
        layout = checkpoint_layout(checkpoint, shards)
        if args.validate_only:
            require("torch" not in sys.modules, "preflight importó PyTorch")
            print(json.dumps({"status": "PASS_NO_CUDA", "plan_sha256": digest(plan),
                              "shards": len(shards), "tensors": sum(map(len, layout.values()))}))
            return
        from datetime import datetime, timezone
        auth = read(args.root / "authorization.json")
        check_authorization(plan, auth, file_digest(native_bytes(auth)), now=datetime.now(timezone.utc))
        identity = validate_armed_operation(args.lease_root, args.root, plan, auth)
        output = args.root / "execution"
        output.mkdir(mode=0o700)
        with (output / "phases.jsonl").open("xb", buffering=0) as stream:
            def trace(phase, **fields):
                stream.write(native_bytes({"phase": phase, "monotonic_ns": monotonic_ns(),
                                           "resources": phase_resources(), **fields}))

            trace("verify_start")
            integrity = verify_qwen_snapshot(checkpoint)
            require(integrity["manifest_sha256"] == MODEL["artifact_manifest_sha256"], "checkpoint no verificado")
            for shard in shards.values():
                shard.check()
            trace("verify_done", verification_ns=integrity["verification_ns"])
            import torch
            import transformers
            torch.set_num_threads(8)
            torch.set_num_interop_threads(1)
            require(torch.__version__ == "2.11.0+cu130" and transformers.__version__ == "5.9.0"
                    and torch.version.cuda == "13.0", "runtime Qwen fuera de calificación")
            model = construct_meta(torch, checkpoint)
            validate_meta(model, layout)
            require(file_digest((checkpoint / "config.json").read_bytes()) == plan["files"]["config"], "configuración sustituida")
            trace("cuda_init_start")
            torch.cuda.init()
            require(torch.cuda.device_count() == 1 and torch.cuda.get_device_capability() == (12, 1)
                    and "GB10" in torch.cuda.get_device_name() and torch.cuda.is_bf16_supported(including_emulation=False),
                    "GB10 CUDA BF16 no acreditada")
            torch.cuda.reset_peak_memory_stats()
            trace("cuda_ready")
            started = monotonic()
            tensors, size = materialize(torch, model, shards, layout, trace)
            load_seconds = monotonic() - started
            peak = torch.cuda.max_memory_allocated()
            reserved = torch.cuda.max_memory_reserved()
            require(size <= peak <= reserved and peak <= 32 * 1024**3, "pico CUDA fuera de presupuesto")
            trace("model_ready", load_seconds=load_seconds, peak_allocated=peak, peak_reserved=reserved)
            del model
            torch.cuda.empty_cache()
            torch.cuda.synchronize()
            require(torch.cuda.memory_allocated() == 0 and torch.cuda.memory_reserved() == 0, "cierre CUDA incompleto")
            trace("references_released")
        proof = dict(status="PASS", operation_sha256=plan["operation_sha256"], plan_sha256=digest(plan),
                     identity=identity, checkpoint_sha256=integrity["manifest_sha256"], tensors=tensors,
                     weights_bytes=size, load_seconds=load_seconds, forwards=0, generations=0,
                     dtype="bfloat16", device="cuda:0", gpu=torch.cuda.get_device_name(), torch=torch.__version__,
                     peak_cuda_allocated=peak, peak_cuda_reserved=reserved, cuda_allocated_after_release=0,
                     phase_sha256=file_digest((output / "phases.jsonl").read_bytes()))
        publish(output / "receipt.json", native_bytes(proof))


if __name__ == "__main__":
    main()
