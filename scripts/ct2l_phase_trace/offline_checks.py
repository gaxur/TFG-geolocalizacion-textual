#!/usr/bin/env python3
"""CPU-only process and ranking checks for the CT2L phase journal."""

import json
import os
from pathlib import Path
import selectors
import signal
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import monotonic_ns, sleep


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from scripts.ct2l_phase_trace.journal import REQUIRED_PHASES, Trace, TraceError, inspect_trace, trace_complete
from scripts.ct2l_phase_trace.worker import ranked_cosines


IDENTITY = {"scope_sha256": "1" * 64, "operation_sha256": "2" * 64}
PHASES = (
    "worker_start", "dependencies_import", "environment_verification", "cuda_initialization", "device_identification",
    "checkpoint_verification", "model_load", "embeddings_load", "text_preprocessing", "tokenization", "input_transfer",
    "text_encoding", "output_transfer", "l2_normalization", "cosine_scoring", "ranking_sort", "cuda_release", "persistence",
    "publication", "worker_close",
)


def require(condition, detail):
    if not condition:
        raise AssertionError(detail)


def fixture(path, interrupted):
    with Trace(path, **IDENTITY, pid=os.getpid()) as trace:
        for phase in PHASES:
            with trace.phase(phase):
                if phase == interrupted:
                    print("READY", flush=True)
                    sleep(60)


def launch_fixture(directory, case, *, interrupt=None, stop=None):
    trace = directory / (case + ".jsonl")
    args = [sys.executable, "-IB", __file__, "--fixture", str(trace), interrupt or "none"]
    with subprocess.Popen(args, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) as process:
        try:
            if interrupt:
                with selectors.DefaultSelector() as selector:
                    selector.register(process.stdout, selectors.EVENT_READ)
                    require(selector.select(timeout=6) and process.stdout.readline() == "READY\n", f"Fixture CT2L sin fase {case}")
                if case == "timeout":
                    try:
                        process.wait(timeout=0.05)
                    except subprocess.TimeoutExpired:
                        pass
                    else:
                        raise AssertionError("El escenario timeout terminó antes del watchdog simulado")
                signal_ns = monotonic_ns()
                process.send_signal(stop)
            _, stderr = process.communicate(timeout=6)
        finally:
            if process.poll() is None:
                process.kill()
                process.wait(timeout=6)
    require(not stderr and process.returncode == (-stop if interrupt else 0), f"Cierre sintético divergente en {case}: {stderr}")
    report = inspect_trace(trace, **IDENTITY, pid=process.pid)
    if interrupt:
        require(not trace_complete(report) and report["last_started"]["phase"] == interrupt
                and [item["phase"] for item in report["open_phases"]] == [interrupt]
                and report["last_event_ns"] <= signal_ns, f"La fase {case} quedó sin recuperar")
        require(report["last_completed"]["phase"] == PHASES[PHASES.index(interrupt) - 1], "La última fase completada diverge")
    else:
        require(trace_complete(report) and set(report["completed_phases"]) == REQUIRED_PHASES, "Traza normal incompleta")
    return trace, process.pid, report


def journal_checks(directory):
    baseline, pid, report = launch_fixture(directory, "normal")
    records = {"normal": {"last_completed": report["last_completed"]["phase"], "records": report["records"],
                          "bytes": report["trace_bytes"], "admissible_trace": True}}
    interruption_cases = (
        ("imports", "dependencies_import", signal.SIGTERM), ("initialization", "cuda_initialization", signal.SIGTERM),
        ("load", "model_load", signal.SIGTERM), ("encoding", "text_encoding", signal.SIGTERM),
        ("before_publication", "persistence", signal.SIGTERM), ("cancelled", "model_load", signal.SIGTERM),
        ("timeout", "cuda_initialization", signal.SIGKILL), ("stopped_memory", "text_encoding", signal.SIGTERM),
    )
    for name, phase, stop in interruption_cases:
        _, _, sample = launch_fixture(directory, name, interrupt=phase, stop=stop)
        records[name] = {"signal": stop.name, "last_started": sample["last_started"]["phase"],
                         "last_completed": sample["last_completed"]["phase"], "records": sample["records"],
                         "admissible_trace": False}

    complete = baseline.read_bytes()
    recovery = directory / "recovered.jsonl"
    recovery.write_bytes(complete + b'{"seq":')
    recovered = inspect_trace(recovery, **IDENTITY, pid=pid)
    require(recovered["truncated_tail_bytes"] == 7 and recovered["verified_prefix_sha256"] == report["trace_sha256"]
            and not trace_complete(recovered), "Un último registro partido pasó a ser resultado válido")
    original_rows = complete.splitlines()
    corrupt = [original_rows[0], b'{"seq":1,"event":"finish","phase":"worker_start","monotonic_ns":0}', *original_rows[2:]]
    invalid = directory / "corrupt.jsonl"
    invalid.write_bytes(b"\n".join(corrupt) + b"\n")
    for path, bound in ((invalid, IDENTITY), (baseline, {**IDENTITY, "operation_sha256": "3" * 64})):
        try:
            inspect_trace(path, **bound, pid=pid)
        except TraceError:
            continue
        raise AssertionError("Se aceptó una traza corrupta o de otra operación")
    return {"process_cases": records, "torn_tail_recovered": True, "invalid_record_rejected": True,
            "cross_operation_rejected": True}


def ranking_check(directory):
    import numpy as np
    from src.tfg_phase0.f4_retrieval import exhaustive_rank, normalize_l2

    generator = np.random.default_rng(20261201)
    matrix = generator.normal(size=(1671, 768)).astype("<f4")
    matrix /= np.linalg.norm(matrix, axis=1)[:, None]
    matrix[1] = matrix[0]
    matrix[2] = matrix[0]
    ids = tuple(f"cell-{index:04}" for index in reversed(range(len(matrix))))
    vector = normalize_l2(generator.normal(size=768), label="fixture")
    with Trace(directory / "ranking.jsonl", **IDENTITY, pid=os.getpid()) as trace:
        observed, effective = ranked_cosines(matrix, ids, vector, trace)
    reference = exhaustive_rank(matrix, ids, vector, len(ids))
    require(observed == reference and effective.tobytes() == normalize_l2(vector).tobytes(), "Cambió el ranking F4 de la fixture")
    ties = [key for key, _ in observed if key in ids[:3]]
    require(ties == sorted(ids[:3]), "Cambió el desempate ascendente")
    return {"synthetic_candidates": len(ids), "dimensions": matrix.shape[1], "rank_and_scores_exact": True,
            "normalization_exact": True, "tie_ids": ties}


def main(output):
    require(os.environ.get("CUDA_VISIBLE_DEVICES") == "", "Las pruebas sintéticas requieren CUDA oculta")
    with TemporaryDirectory(prefix="ct2l-trace-check-") as temporary:
        directory = Path(temporary)
        result = {"contract": "ct2l-phase-trace-offline-proof/v1", "status": "PASS", "journal": journal_checks(directory),
                  "ranking": ranking_check(directory), "model_loads": 0, "inferences": 0, "downloads": 0}
    require("torch" not in sys.modules and "clip" not in sys.modules, "Las pruebas importaron modelos")
    with output.open("x", encoding="utf-8") as file:
        json.dump(result, file, sort_keys=True, indent=2)
        file.write("\n")


if __name__ == "__main__":
    if sys.argv[1] == "--fixture":
        fixture(Path(sys.argv[2]), sys.argv[3])
    else:
        main(Path(sys.argv[1]))
