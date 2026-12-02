#!/usr/bin/env python3
"""Sonda CPU sintética de lectura acotada de pesos BF16 con RWF_DONTCACHE."""

import argparse
import ctypes
import json
import mmap
import os
import struct
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter


BLOCK_BYTES = 1024 * 1024
RWF_DONTCACHE = getattr(os, "RWF_DONTCACHE", 0x80)


def resident_pages(path):
    libc = ctypes.CDLL(None, use_errno=True)
    libc.mincore.argtypes = (ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_ubyte))
    with path.open("rb") as stream, mmap.mmap(stream.fileno(), 0, access=mmap.ACCESS_COPY) as mapping:
        pages = (len(mapping) + mmap.PAGESIZE - 1) // mmap.PAGESIZE
        vector = (ctypes.c_ubyte * pages)()
        address = ctypes.addressof(ctypes.c_char.from_buffer(mapping))
        if libc.mincore(address, len(mapping), vector):
            error = ctypes.get_errno()
            raise OSError(error, os.strerror(error), path)
        return {"resident": sum(value & 1 for value in vector), "total": pages}


def prepare_cold_fixture(shards):
    for shard in shards:
        # Solo los archivos temporales que acaba de crear la sonda.
        with shard.open("rb") as stream:
            os.fsync(stream.fileno())
            os.posix_fadvise(stream.fileno(), 0, 0, os.POSIX_FADV_DONTNEED)
    return {path.name: resident_pages(path) for path in shards}


def read_exact(fd, buffer, offset, flags):
    while len(buffer):
        count = os.preadv(fd, [buffer], offset, flags)
        if not count:
            raise ValueError("Fin de archivo dentro de un tensor")
        buffer = buffer[count:]
        offset += count


def read_fixture_shard(path, scratch, weights, torch):
    # El índice lo generó save_pretrained en un directorio privado de la sonda.
    with path.open("rb", buffering=0) as stream:
        header_bytes, = struct.unpack("<Q", stream.read(8))
        header = json.loads(stream.read(header_bytes))
        fd = stream.fileno()
        for name, entry in header.items():
            if name == "__metadata__":
                continue
            if entry["dtype"] != "BF16" or name in weights:
                raise ValueError(f"Tensor inesperado: {name}")
            start, end = entry["data_offsets"]
            tensor = torch.empty(entry["shape"], dtype=torch.bfloat16)
            target = tensor.reshape(-1).view(torch.uint8)
            if end - start != target.numel():
                raise ValueError(f"Tamaño de tensor divergente: {name}")
            for block in range(0, target.numel(), len(scratch)):
                length = min(len(scratch), target.numel() - block)
                read_exact(fd, scratch[:length], 8 + header_bytes + start + block, RWF_DONTCACHE)
                target[block:block + length].copy_(torch.frombuffer(scratch, dtype=torch.uint8, count=length))
            weights[name] = tensor


def run(parent):
    os.environ["CUDA_VISIBLE_DEVICES"] = ""
    os.environ["HF_HUB_OFFLINE"] = "1"
    import torch
    import transformers
    from transformers import Qwen3Config, Qwen3ForCausalLM

    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    torch.manual_seed(1)
    config = Qwen3Config(vocab_size=16_384, hidden_size=128, intermediate_size=256,
                         num_hidden_layers=2, num_attention_heads=4, num_key_value_heads=2,
                         head_dim=32, pad_token_id=0)
    config._attn_implementation = "sdpa"
    original = Qwen3ForCausalLM(config).to(dtype=torch.bfloat16)
    with TemporaryDirectory(prefix="qwen-dropbehind-", dir=parent) as temporary:
        folder = Path(temporary)
        original.save_pretrained(folder, max_shard_size="2MB")
        del original
        shards = sorted(folder.glob("*.safetensors"))
        if len(shards) < 2:
            raise ValueError("La fixture debe cruzar varios shards")

        mmap_before = prepare_cold_fixture(shards)
        started = perf_counter()
        reference = Qwen3ForCausalLM.from_pretrained(folder, dtype=torch.bfloat16, device_map="cpu",
                                                     attn_implementation="sdpa", local_files_only=True)
        # from_pretrained puede dejar las vistas sin materializar si aún no se han leído.
        for param in reference.parameters():
            param.detach().clone()
        mmap_seconds = perf_counter() - started
        mmap_after = {path.name: resident_pages(path) for path in shards}

        # Suelta los mmap de referencia antes de preparar el segundo brazo.
        reference_state = {name: value.clone() for name, value in reference.state_dict().items()}
        input_ids = torch.tensor([[7, 243, 21, 530, 17, 5]])
        with torch.inference_mode():
            logits = reference(input_ids).logits
            tokens = reference.generate(input_ids, max_new_tokens=4, do_sample=False)
        del reference, param

        dropbehind_before = prepare_cold_fixture(shards)
        weights = {}
        scratch = memoryview(bytearray(BLOCK_BYTES))
        started = perf_counter()
        for shard in shards:
            read_fixture_shard(shard, scratch, weights, torch)
        dropbehind_seconds = perf_counter() - started
        dropbehind_after = {path.name: resident_pages(path) for path in shards}

        streamed = Qwen3ForCausalLM(config).eval()
        streamed.load_state_dict(weights, strict=True, assign=True)
        with torch.inference_mode():
            same_logits = torch.equal(logits, streamed(input_ids).logits)
            same_tokens = torch.equal(tokens, streamed.generate(input_ids, max_new_tokens=4, do_sample=False))
        same_weights = weights.keys() == reference_state.keys() and all(
            torch.equal(value, reference_state[name]) for name, value in weights.items()
        )
        return {
            "scope": "synthetic_qwen3_cpu_only",
            "torch": torch.__version__, "transformers": transformers.__version__,
            "cuda_initialized": torch.cuda.is_initialized(),
            "bf16_tensors": len(weights), "payload_bytes": sum(x.numel() * x.element_size() for x in weights.values()),
            "staging_bytes": len(scratch), "page_bytes": mmap.PAGESIZE,
            "same_weights": same_weights, "same_logits": same_logits, "same_tokens": same_tokens,
            "mmap": {"before": mmap_before, "after": mmap_after, "fixture_seconds": mmap_seconds},
            "dropbehind": {"before": dropbehind_before, "after": dropbehind_after,
                           "fixture_seconds": dropbehind_seconds},
        }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", type=Path, required=True,
                        help="Directorio del sistema de archivos que se quiere comprobar")
    outcome = run(parser.parse_args().workspace.resolve(strict=True))
    print(json.dumps(outcome, indent=2))
    return 0 if all(outcome[key] for key in ("same_weights", "same_logits", "same_tokens")) else 1


if __name__ == "__main__":
    raise SystemExit(main())
