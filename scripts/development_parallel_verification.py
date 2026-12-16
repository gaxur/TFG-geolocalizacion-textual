"""Verificación íntegra por archivo para los workers GB10 de desarrollo.

Los buffers y los hilos son locales al despacho. No se guarda ningún
resultado entre operaciones. Las trazas se publican desde el hilo principal.
"""

from inspect import getsource
from pathlib import Path


def parallel_dq_verification(shards, manifest, phase):
    from concurrent.futures import ThreadPoolExecutor
    from hashlib import sha256
    from scripts.dq_gb10_ats_q1 import BLOCK_BYTES, RWF_DONTCACHE, read_exact, require

    entries = manifest["shards"]
    names = [entry["filename"] for entry in entries]
    require(len(names) == len(shards) > 0 and set(names) == set(shards), "Shards DQ no biyectivos")

    def verify(expected):
        shard = shards[expected["filename"]]
        shard.check()
        digest = sha256()
        end = expected["size_bytes"]
        buffer = memoryview(bytearray(BLOCK_BYTES))
        for offset in range(0, end, BLOCK_BYTES):
            shard.check_lease()
            block = buffer[:min(BLOCK_BYTES, end - offset)]
            read_exact(shard.stream.fileno(), block, offset, RWF_DONTCACHE)
            digest.update(block)
        shard.check()
        require(digest.hexdigest() == expected["sha256"], "SHA-256 de shard DQ-Pilot divergente")
        return expected["filename"]

    with ThreadPoolExecutor(max_workers=min(4, len(names))) as pool:
        checked = list(pool.map(verify, entries))
    for name in checked:
        shards[name].check()
        phase("shard_verified", shard=name, verification_workers=min(4, len(names)))


def ordered_snapshot_hash(root, tree_hash, read_file, report):
    """Mantiene el serializador, las rutas y el orden del manifiesto canónico."""
    from concurrent.futures import ThreadPoolExecutor

    def identity(path):
        status = path.stat()
        return (status.st_dev, status.st_ino, status.st_size, status.st_mtime_ns, status.st_ctime_ns)

    def inputs():
        return {p: identity(p) for p in sorted(root.rglob("*"))
                if p.is_file() and ".cache" not in p.relative_to(root).parts}

    previous = inputs()

    def verify(path):
        result = read_file(path, previous[path][2])
        if identity(path) != previous[path] or result["bytes_read"] != previous[path][2]:
            raise ValueError("Identidad del snapshot alterada durante la verificación")
        return result

    # Los archivos pequeños no deben retrasar el inicio de los shards grandes.
    queue = sorted(previous, key=lambda p: previous[p][2], reverse=True)
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = dict(zip(queue, pool.map(verify, queue), strict=True))

    def checked(path, size):
        if path not in results or previous[path] != identity(path) or previous[path][2] != size:
            raise ValueError("Archivo ajeno al snapshot comprobado")
        return results.pop(path)

    manifest = tree_hash(root, read_file=checked, report=report)
    if results or previous != inputs():
        raise ValueError("El conjunto de archivos del snapshot ha cambiado")
    return manifest


def parallel_qwen_verification(root):
    from scripts.qwen_snapshot_verification import (
        BLOCK_BYTES, MODEL, hash_checkpoint_file, hash_tree_manifest, require, verify_snapshot,
    )

    verify_snapshot(root, full=False)

    def verify(path, size):
        return hash_checkpoint_file(path, size, bytearray(BLOCK_BYTES), dropbehind_required=True)

    files = []
    digest = ordered_snapshot_hash(root, hash_tree_manifest, verify, files.append)
    require(digest == MODEL["artifact_manifest_sha256"], "Manifiesto SHA-256 de Qwen divergente")
    return {"manifest_sha256": digest, "files": files}


def bind_verification(scope, write, substitute_once, binding):
    """Genera solo copias ligadas al expediente, sin tocar las fuentes conservadas."""
    reference = scope["dq_thp_candidate"]["candidate"]
    backend = Path(reference["path"])
    if binding(backend) != reference:
        raise ValueError("El backend DQ de origen ha cambiado")
    source = substitute_once(backend.read_text(),
        "        verified_payloads(self.shards, manifest, self.phase.mark)",
        "        parallel_dq_verification(self.shards, manifest, self.phase.mark)")
    source = substitute_once(source, "load_mapper, materialize_rope, verified_payloads",
                             "load_mapper, materialize_rope")
    source += "\n\n" + getsource(parallel_dq_verification)
    compile(source, backend.name, "exec")
    successor = write(backend.name, source.encode())
    scope["dq_thp_candidate"]["candidate"] = successor
    scope["development_parallel_verification"] = {
        "workers": 4, "dq_parent": reference, "source": binding(Path(__file__).resolve()),
        "scope": "per_dispatch", "reuse_across_processes": False, "dropbehind_required": True,
    }


def render_qwen_probe(source, replace):
    source = replace(source, "    from scripts.qwen_snapshot_verification import verify_qwen_snapshot\n", "")
    source = replace(source, "    integrity = verify_qwen_snapshot(checkpoint)",
                     "    integrity = parallel_qwen_verification(checkpoint)")
    source = replace(source, 'trace("checkpoint_verify_done", checkpoint_sha256=integrity["manifest_sha256"])',
                     'trace("checkpoint_verify_done", checkpoint_sha256=integrity["manifest_sha256"], '
                     'verification_workers=4, verified_files=len(integrity["files"]))')
    # En la vista importada y como entrada CLI, el verificador tiene que
    # estar definido antes de cualquier invocación de main.
    entry = 'if __name__ == "__main__":\n    raise SystemExit(main())'
    helpers = getsource(ordered_snapshot_hash) + "\n\n" + getsource(parallel_qwen_verification)
    source = replace(source, entry, helpers + "\n\n" + entry)
    compile(source, "run_gb10_ats_probe.py", "exec")
    return source.encode()


def bind_qwen_worker(source, replace):
    source = replace(source, "    from run_gb10_ats_probe import qwen_ats_probe\n", "")
    return replace(source, '    proof = qwen_ats_probe(Path(expected["checkpoint"]), trace,', '''    # Importar exactamente el auxiliar de la vista sellada en el plan.
    probe_path = Path(original.__file__).resolve().with_name("run_gb10_ats_probe.py")
    probe_bytes = probe_path.read_bytes()
    require(sha256(probe_bytes).hexdigest() == plan["files"][str(probe_path)],
            "Sonda de verificación distinta de la ligada al plan")
    probe_scope = {"__file__": str(probe_path), "__name__": "qwen_ats_sealed_probe"}
    exec(compile(probe_bytes, str(probe_path), "exec"), probe_scope)
    proof = probe_scope["qwen_ats_probe"](Path(expected["checkpoint"]), trace,''')
