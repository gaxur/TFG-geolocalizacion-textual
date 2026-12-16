"""Observación pasiva para ordenar trabajo de desarrollo antes de DQ.

No concede permisos ni modifica la ventana de StageLease o MemoryGuard.
Las magnitudes de /proc/meminfo se conservan en KiB, PSI en microsegundos.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import time

# Presupuesto de planificación para este ensayo. Máximo descenso de
# MemAvailable observado en los 24 despachos de referencia, redondeado
# hacia arriba a GiB enteros, más 1 GiB de variación de la ventana.
FREE_KIB = 4 * 1024**2
SIGNALS = ("pgscan_kswapd", "pgscan_direct", "pgsteal_direct", "allocstall_normal",
           "allocstall_movable", "pswpin", "pswpout", "oom_kill")
MEMORY = ("MemFree", "MemAvailable", "AnonPages", "Cached", "SwapFree", "SwapTotal")


def sample():
    mem = {k.rstrip(":"): int(v) for k, v, *_ in map(str.split, Path("/proc/meminfo").read_text().splitlines())}
    vm = dict(map(str.split, Path("/proc/vmstat").read_text().splitlines()))
    pressure = {line.split()[0]: int(line.split("total=")[1])
                for line in Path("/proc/pressure/memory").read_text().splitlines()}
    return dict(t=time.monotonic_ns(), wall=time.time_ns(), memory={k: mem[k] for k in MEMORY},
                counters={k: int(vm[k]) for k in SIGNALS}, psi={k: pressure[k] for k in ("some", "full")})


def reasons(rows, now):
    """Una ventana limpia solo permite proseguir la preparación ordinaria."""
    if not rows or not 0 <= now - rows[-1]["t"] <= 3_000_000_000:
        return ["stale"]
    if not 60_000_000_000 <= rows[-1]["t"] - rows[0]["t"] <= 63_000_000_000:
        return ["incomplete"]
    issues = set()
    for a, b in zip(rows, rows[1:]):
        if not 0 < b["t"] - a["t"] <= 3_000_000_000:
            issues.add("gap")
        for group, keys in (("psi", ("some", "full")), ("counters", SIGNALS), ("memory", ("SwapFree", "SwapTotal"))):
            issues.update(k for k in keys if a[group][k] != b[group][k])
    if min(row["memory"]["MemFree"] for row in rows) < FREE_KIB:
        issues.add("free")
    return sorted(issues)


def recent(path):
    with path.open("rb") as stream:
        stream.seek(max(0, path.stat().st_size - 65536))
        if stream.tell():
            stream.readline()
        lines = stream.readlines()
    rows = [json.loads(line) for line in lines if line.endswith(b"\n")]
    if not rows:
        return []
    i = len(rows) - 1
    while i and rows[-1]["t"] - rows[i]["t"] < 60_000_000_000:
        i -= 1
    return rows[i:]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trace", type=Path)
    parser.add_argument("--collect", type=int, help="Duración máxima en segundos")
    args = parser.parse_args()
    if args.collect is None:
        rows = recent(args.trace)
        issues = reasons(rows, time.monotonic_ns())
        print(json.dumps({"defer": issues, "samples": len(rows), "dispatch_allowed": False,
                          "minimum_free_kib": min((r["memory"]["MemFree"] for r in rows), default=None)}))
        return int(bool(issues))
    start = time.monotonic()
    with args.trace.open("x") as stream:
        for i in range(0, args.collect + 1, 2):
            time.sleep(max(0, start + i - time.monotonic()))
            print(json.dumps(sample(), separators=(",", ":")), file=stream, flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
