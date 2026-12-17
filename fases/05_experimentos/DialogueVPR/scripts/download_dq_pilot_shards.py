#!/usr/bin/env python3
"""Descarga secuencial fail-closed de los cuatro shards DQ-Pilot autorizados."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import threading
import time
from pathlib import Path

MODEL_ID = "graysonggg/dlgpr"
REVISION = "cf5c7b8a79ce055a83706fcbe0b94edf31b1cb40"
FINAL_RESERVE_BYTES = 5 * 1024**3
SHARDS = {
    "model-00001-of-00004.safetensors": (4968243304, "0b1ad543bfb04df37e421d79d734d92bfc97e049cff29698ee0b40e229777b32"),
    "model-00002-of-00004.safetensors": (4991495816, "006fcfec693e689d8a0897d8885c737afc79bd316b51d7d1c73f3807e9859137"),
    "model-00003-of-00004.safetensors": (4932751040, "4085adf2f29ae496e13c3f5929d6054003c08e59f6fbc7ab915821ce1f44945a"),
    "model-00004-of-00004.safetensors": (1691924384, "ca2531310ae63010c9022b57a4e7504ccc9924f73b040ecfab65d2dc15a7e65e"),
}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def verify_shard(path: Path, expected_size: int, expected_sha256: str) -> bool:
    return path.is_file() and not path.is_symlink() and path.stat().st_size == expected_size and sha256(path) == expected_sha256


def available_bytes(path: Path) -> int:
    return shutil.disk_usage(path).free


def incomplete_files(destination: Path) -> list[Path]:
    cache = destination / ".cache" / "huggingface" / "download"
    return sorted(cache.glob("*.incomplete")) if cache.is_dir() else []


def install_zero_retry_http() -> None:
    """Desactiva Xet y los retries recursivos del stream de huggingface_hub."""
    os.environ["HF_HUB_DISABLE_XET"] = "1"
    from huggingface_hub import file_download

    original_http_get = file_download.http_get
    original_stream_backoff = file_download.http_stream_backoff

    def zero_retry_http_get(url, temp_file, **kwargs):
        kwargs["_nb_retries"] = 0
        return original_http_get(url, temp_file, **kwargs)

    def zero_retry_stream_backoff(*args, **kwargs):
        kwargs["max_retries"] = 0
        kwargs["retry_on_exceptions"] = ()
        kwargs["retry_on_status_codes"] = ()
        return original_stream_backoff(*args, **kwargs)

    file_download.http_get = zero_retry_http_get
    file_download.http_stream_backoff = zero_retry_stream_backoff
    file_download._DEFAULT_RETRY_ON_EXCEPTIONS = ()
    file_download._DEFAULT_RETRY_ON_STATUS_CODES = ()


def monitor_download(destination: Path, stop: threading.Event, samples: list[dict]) -> None:
    while not stop.is_set():
        partials = incomplete_files(destination)
        samples.append({
            "monotonic_s": time.monotonic(),
            "free_bytes": available_bytes(destination),
            "incomplete_bytes": sum(path.stat().st_size for path in partials if path.is_file()),
            "incomplete_files": [str(path) for path in partials],
        })
        stop.wait(0.25)


def load_authorization(path: Path, destination: Path) -> dict:
    document = json.loads(path.read_text(encoding="utf-8"))
    self_sha256 = sha256(Path(__file__))
    if (
        document.get("contract_version") != "dq-pilot3-shard-download-authorization-v1"
        or document.get("approved") is not True
        or document.get("model_id") != MODEL_ID
        or document.get("revision") != REVISION
        or document.get("destination") != str(destination)
        or document.get("filenames") != list(SHARDS)
        or document.get("maximum_downloads") != 4
        or document.get("automatic_retries") != 0
        or document.get("maximum_concurrent_downloads") != 1
        or document.get("resume_incomplete_permitted") is not False
        or document.get("xet_permitted") is not False
        or document.get("secondary_cache_copy_permitted") is not False
        or document.get("minimum_final_reserve_bytes") != FINAL_RESERVE_BYTES
        or document.get("downloader_sha256") != self_sha256
        or document.get("docker_modification_permitted") is not False
        or document.get("gpu_permitted") is not False
        or document.get("inference_permitted") is not False
        or document.get("training_permitted") is not False
        or document.get("one_shot") is not True
        or document.get("authorization_consumed") is not False
    ):
        raise SystemExit("autorización de shards ausente o incompatible; no se abrió red")
    return document


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--destination", type=Path, required=True)
    parser.add_argument("--authorization", type=Path)
    parser.add_argument("--preflight-only", action="store_true")
    parser.add_argument("--execute", action="store_true")
    args = parser.parse_args()
    destination = args.destination.resolve()
    if not destination.is_dir() or destination.is_symlink():
        raise SystemExit("destination debe existir, ser directorio real y estar en un volumen autorizado")
    if not os.access(destination, os.W_OK):
        raise SystemExit("destination no es escribible")

    verified = {}
    missing_bytes = 0
    for filename, (size, digest) in SHARDS.items():
        path = destination / filename
        ok = verify_shard(path, size, digest) if path.exists() else False
        if path.exists() and not ok:
            raise SystemExit(f"shard existente incompatible: {filename}")
        verified[filename] = ok
        if not ok:
            missing_bytes += size
    partials = incomplete_files(destination)
    free = available_bytes(destination)
    required = missing_bytes + FINAL_RESERVE_BYTES
    report = {
        "status": "PREFLIGHT_PASS" if free >= required and not partials else "BLOCKED_INCOMPLETE_FILES_PRESENT" if partials else "BLOCKED_INSUFFICIENT_SPACE",
        "destination": str(destination),
        "free_bytes": free,
        "missing_weight_bytes": missing_bytes,
        "required_free_bytes": required,
        "final_reserve_bytes": FINAL_RESERVE_BYTES,
        "verified_shards": verified,
        "incomplete_files": [str(path) for path in partials],
        "download_strategy": "sequential_local_dir_same_filesystem_http_xet_disabled_zero_stream_retries",
        "maximum_concurrent_downloads": 1,
        "automatic_retries": 0,
        "network_opened": False,
    }
    if args.preflight_only:
        print(json.dumps(report, sort_keys=True))
        return 0 if report["status"] == "PREFLIGHT_PASS" else 2
    if not args.execute:
        raise SystemExit("use --preflight-only o --execute; no se abrió red")
    if report["status"] != "PREFLIGHT_PASS":
        raise SystemExit("espacio insuficiente según margen; no se abrió red")
    if args.authorization is None:
        raise SystemExit("--authorization es obligatorio para --execute; no se abrió red")
    load_authorization(args.authorization, destination)

    install_zero_retry_http()
    from huggingface_hub import hf_hub_download

    downloaded = 0
    telemetry = []
    for filename, (size, digest) in SHARDS.items():
        path = destination / filename
        if verify_shard(path, size, digest):
            continue
        remaining = sum(
            shard_size
            for shard_name, (shard_size, _) in SHARDS.items()
            if not (destination / shard_name).is_file()
        )
        if available_bytes(destination) < remaining + FINAL_RESERVE_BYTES:
            raise SystemExit("margen de seguridad insuficiente antes del siguiente shard")
        if incomplete_files(destination):
            raise SystemExit("existe un temporal incompleto; no se reanudó ni inició otro shard")
        free_before = available_bytes(destination)
        started = time.perf_counter()
        samples: list[dict] = []
        stop_monitor = threading.Event()
        monitor = threading.Thread(target=monitor_download, args=(destination, stop_monitor, samples), daemon=True)
        monitor.start()
        try:
            resolved = Path(
                hf_hub_download(
                    repo_id=MODEL_ID,
                    revision=REVISION,
                    filename=filename,
                    local_dir=destination,
                    force_download=False,
                    etag_timeout=10,
                )
            )
        finally:
            stop_monitor.set()
            monitor.join(timeout=2)
        elapsed_ms = (time.perf_counter() - started) * 1000
        if resolved.resolve() != path.resolve() or not verify_shard(path, size, digest):
            raise SystemExit(f"integridad fallida tras descarga: {filename}")
        partials_after = incomplete_files(destination)
        if partials_after:
            raise SystemExit(f"temporales incompletos tras descargar {filename}")
        free_after = available_bytes(destination)
        telemetry.append({
            "filename": filename,
            "expected_size_bytes": size,
            "expected_sha256": digest,
            "free_bytes_before": free_before,
            "free_bytes_after": free_after,
            "filesystem_bytes_consumed": max(0, free_before - free_after),
            "elapsed_ms": elapsed_ms,
            "temporary_directory": str(destination / ".cache" / "huggingface" / "download"),
            "temporary_files_after": [],
            "monitor_samples": len(samples),
            "minimum_free_bytes_observed": min((sample["free_bytes"] for sample in samples), default=free_after),
            "maximum_incomplete_bytes_observed": max((sample["incomplete_bytes"] for sample in samples), default=0),
            "maximum_incomplete_file_count": max((len(sample["incomplete_files"]) for sample in samples), default=0),
            "automatic_retries": 0,
            "integrity_pass": True,
        })
        downloaded += 1
    if not all(verify_shard(destination / name, size, digest) for name, (size, digest) in SHARDS.items()):
        raise SystemExit("checkpoint incompleto tras descarga")
    print(json.dumps({"status": "SHARDS_DOWNLOADED_AND_VERIFIED", "downloaded": downloaded, "destination": str(destination), "free_bytes_after": available_bytes(destination), "final_reserve_bytes": FINAL_RESERVE_BYTES, "automatic_retries": 0, "maximum_concurrent_downloads": 1, "xet_disabled": True, "telemetry": telemetry}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
