"""Contraste sin despacho de una ronda física contra un control de desarrollo.

Los recibos y sus sellos independientes proceden del supervisor y la custodia.
Ni los autentica este lector ni permite que una simulación otorgue autoridad.
"""
from __future__ import annotations

import re
from .dialogue_text_blocks import digest

STEPS = (("qwen", 32, 240), ("crosstext2loc", 24, 240), ("dq_pilot", 32, 300))
SECOND = 10**9
TOTAL_SECONDS = 1080
DRAIN_SECONDS = 60
GIB = 1024**3


def _check(test, reason):
    if not test:
        raise ValueError(reason)


def _seal(value):
    return isinstance(value, str) and re.fullmatch("[0-9a-f]{64}", value) is not None


def proposal(control):
    """Propuesta inerte. Cada entrada posterior depende de un resultado sellado."""
    _check(control["round"] in (0, 1, 2) and type(control["round"]) is int, "Ronda inválida")
    _check(control["ct2l_physical"] is True and control["ground_truth_used"] is False, "Alcance")
    _check(control["clean_text"] is True and type(control["attempt"]) is int and control["attempt"] == 1, "Prefijo o intento")
    _check(type(control["positions"]) is int and 2 <= control["positions"] <= 300, "CLIP")
    _check(control["counts"] == [1671, 50, 10], "Galería, reserva o panel")
    _check(all(_seal(control[k]) for k in (
        "profile", "prefix", "assets", "text", "tokens", "ranking", "reserve", "panel",
        "ordered_photos", "prompt", "decoder", "literal", "admission"
    )), "Referencia incompleta")
    _check(len(set(control["operations"])) == len(control["operations"]) == 3
           and all(map(_seal, control["operations"])), "Operaciones de referencia")
    outcomes = (
        ("text", "tokens", "positions"),
        ("ranking", "reserve", "counts"),
        ("literal", "admission"),
    )
    inputs = (
        ("profile", "prefix"),
        ("text", "tokens", "assets"),
        ("prefix", "ranking", "reserve", "panel", "ordered_photos", "prompt", "decoder"),
    )
    steps = []
    for (name, gib, seconds), before, after in zip(STEPS, inputs, outcomes, strict=True):
        steps.append(dict(component=name, memory_max=gib*GIB, max_s=seconds, calls=1,
                          input=digest({k: control[k] for k in before}),
                          expected=digest({k: control[k] for k in after})))
    return dict(control=digest(control), sequence=steps, total_s=TOTAL_SECONDS,
                drain_reserved_s=DRAIN_SECONDS, host_floor=40*GIB, simultaneous=False,
                max_new_tokens=1024, retries=0, review="separate", issued=0,
                fresh_authority_required=True, dispatch_allowed=False, residency_allowed=False)


def compare(control, record, *, control_sha256, record_sha256):
    """Coteja un registro reducido. Las huellas de entrada se obtienen fuera del registro."""
    return _contrast(control, record, control_sha256, record_sha256, interrupted=False)


def interruption(control, record, *, control_sha256, record_sha256):
    """Audita un corte entre hijos ya conciliados. Un hijo en vuelo exige custodia aparte."""
    return _contrast(control, record, control_sha256, record_sha256, interrupted=True)


def _contrast(control, record, control_sha256, record_sha256, *, interrupted):
    _check(digest(control) == control_sha256 and digest(record) == record_sha256, "Sello exterior")
    plan = proposal(control)
    _check(record["proposal"] == digest(plan) and record["ground_truth_used"] is False, "Plan")
    _check(record["mode"] in ("simulation", "ordinary", "composed"), "Procedencia")
    _check(record["host"] == "GB10" and record["continuous"] is True, "Host o vigilancia")
    _check(_seal(record["trace"]) and _seal(record["session"]) and _seal(record["clock"]), "Identidad")
    _check(type(record["max_gap_ns"]) is int and 0 < record["max_gap_ns"] <= 3*SECOND, "Muestreo")
    _check(record["warning"] is False and record["monitor_loss"] is False, "Interrumpir")
    start, end = record["begin_ns"], record["end_ns"]
    _check(type(start) is type(end) is int and 0 < start < end <= start+TOTAL_SECONDS*SECOND, "Plazo total")
    count = len(record["children"])
    _check(count <= len(STEPS) if interrupted else count == len(STEPS), "Número de hijos")
    _check(interrupted == ("interruption" in record), "Modo de corte")
    used = set(control["operations"])
    previous = start
    parent = record["proposal"]
    for child, step in zip(record["children"], plan["sequence"][:count], strict=True):
        _check(digest(child["step"]) == digest(step), "Presupuesto o entrada")
        _check(child["session"] == record["session"] and child["clock"] == record["clock"], "Continuidad")
        _check(child["parent"] == parent and child["output"] == step["expected"], "Vínculo o equivalencia")
        for field in ("operation", "terminal", "monitor", "release", "preflight", "postflight"):
            value = child[field]
            _check(_seal(value) and value not in used, "Recibo repetido o inválido")
            used.add(value)
        begin, finish = child["begin_ns"], child["release_ns"]
        _check(type(begin) is type(finish) is int and previous <= begin < finish <= end, "Solape")
        _check(finish-begin <= step["max_s"]*SECOND and finish <= start+(TOTAL_SECONDS-DRAIN_SECONDS)*SECOND,
               "Ejecución fuera de plazo")
        _check(child["status"] == "SUCCEEDED" and child["physical"] is True
               and child["invocations"] == 1 and type(child["invocations"]) is int, "Resultado físico")
        _check(all(child[k] is True for k in (
            "lease_exclusive", "watchdog", "monitor_ok", "unloaded", "no_processes",
            "cuda_clear", "cgroup_removed", "window_valid", "isolation"
        )), "Liberación, estabilidad o aislamiento incompletos")
        _check(type(child["minimum_available"]) is int and child["minimum_available"] >= plan["host_floor"]
               and type(child["peak"]) is int and 0 < child["peak"] <= step["memory_max"], "Memoria")
        previous, parent = finish, child["release"]
    _check(record["final_release"] == parent, "Cierre")
    if record["mode"] == "composed":
        _verify_composed(record, plan["host_floor"])
    if interrupted:
        stop = record["interruption"]
        _check(stop["parent"] == parent and stop["session"] == record["session"]
               and stop["clock"] == record["clock"], "Corte ajeno")
        instant = stop["at_ns"]
        _check(type(instant) is int and previous <= instant < end
               and end-instant <= DRAIN_SECONDS*SECOND, "Drenaje")
        _check(_seal(stop["receipt"]) and stop["receipt"] not in used | {parent}, "Recibo de corte")
        _check(all(stop[k] is True for k in ("drained", "lease_free", "cuda_clear", "cgroups_gone",
                                             "children_reconciled", "revoked")), "Cierre incompleto")
        _check(stop["in_flight"] is False and stop["published"] is False, "Requiere conciliación")
        # No se convierte la generación en una pregunta aprobada por el revisor.
        resume = plan["sequence"][count]["component"] if count < len(STEPS) else "review"
        return dict(mode=record["mode"], completed=count, next_component=resume,
                    last_release=parent if count else None, requires_new_authority=True,
                    dispatch_allowed=False, authority_verified=False, certifies_composition=False,
                    certifies_latency=False, residency_allowed=False)
    return dict(mode=record["mode"], compatible=True, wall_ns=end-start, dispatch_allowed=False,
                authority_verified=False, certifies_composition=False, certifies_latency=False)


def _verify_composed(record, floor):
    """El resumen de un ensayo real debe estar respaldado por sus medidas."""
    from itertools import pairwise

    trace = record.get("host_samples")
    _check(isinstance(trace, list) and len(trace) >= 2 and digest(trace) == record["trace"], "Traza del host")
    _check(trace[0]["t"] <= record["begin_ns"] and trace[-1]["t"] >= record["end_ns"], "Cobertura del ensayo")
    for left, right in pairwise(trace):
        dt, wall = right["t"] - left["t"], right["wall"] - left["wall"]
        _check(type(dt) is type(wall) is int and 0 < dt <= record["max_gap_ns"]
               and wall > 0 and abs(wall - dt) < SECOND//10, "Cadencia del ensayo")
    children = record["children"]
    if len(children) >= 2:
        ct = children[1]
        _check(all(k in ct for k in ("samples", "peak_receipt", "peak_sha256")), "Falta el pico de CT2L")
        verify_peak(ct["samples"], ct, ct["peak_receipt"], receipt_sha256=ct["peak_sha256"])
    for before, after in pairwise(children):
        start, end = before["release_ns"], after["begin_ns"]
        i = max(k for k, row in enumerate(trace) if row["t"] <= start)
        j = next(k for k, row in enumerate(trace) if row["t"] >= end)
        verify_transitions(trace[i:j+1], start=start, end=end, floor=floor,
                           expected_digest=after.get("transition_sha256"), clock="t")


def verify_peak(samples, child, receipt, *, receipt_sha256):
    """Contrasta el máximo de cgroup v2 con el último recibo anterior a su retirada."""
    _check(digest(receipt) == receipt_sha256 and receipt["source"] == "memory.peak", "Origen del pico")
    _check(receipt["operation"] == child["operation"] and receipt["monitor"] == child["monitor"]
           and receipt["after_exit"] is True and receipt["before_removal"] is True, "Cierre ajeno")
    _check(bool(samples) and digest(samples) == child["monitor"], "Muestras")
    device, inode = receipt["device"], receipt["inode"]
    _check(type(device) is type(inode) is int and device >= 0 and inode > 0, "Identidad cgroup")
    peak = receipt["peak"]
    _check(type(peak) is int and 0 < peak == child["peak"] <= child["step"]["memory_max"], "Pico")
    previous = child["begin_ns"]
    for row in samples:
        stamp, current = row["monotonic_ns"], row["current"]
        _check(row["operation"] == child["operation"] and (row["device"], row["inode"]) == (device, inode)
               and type(row["device"]) is type(row["inode"]) is int, "Cambio de cgroup")
        _check(type(stamp) is int and previous <= stamp and type(current) is int and 0 <= current <= peak,
               "Medida fuera del intervalo o superior al pico")
        previous = stamp + 1
    _check(type(receipt["at_ns"]) is int and previous <= receipt["at_ns"] < child["release_ns"], "Fuera del cierre")


def verify_transitions(rows, *, start, end, expected_digest, floor, clock="wall"):
    """Comprueba la señal del host entre dos operaciones sin conceder una ventana."""
    from itertools import pairwise

    _check(len(rows) >= 2 and digest(rows) == expected_digest, "Traza")
    _check(clock in ("wall", "t") and type(start) is type(end) is int
           and rows[0][clock] <= start < end <= rows[-1][clock],
           "Cobertura temporal")
    _check(type(floor) is int and floor >= 40*GIB, "Suelo")
    signals = ("pgscan_kswapd", "pgscan_direct", "pgsteal_direct", "allocstall_normal",
               "allocstall_movable", "pswpin", "pswpout", "oom_kill")
    counters = None
    for row in rows:
        memory = row["memory"]
        values = (row["psi"]["some"], row["psi"]["full"], memory["SwapFree"], memory["SwapTotal"],
                  *(row["counters"][k] for k in signals))
        _check(all(type(v) is int and v >= 0 for v in (*values, row["wall"], row["t"],
                                                       memory["MemAvailable"], memory["MemFree"])), "Datos")
        _check(memory["MemAvailable"]*1024 >= floor and memory["MemFree"] >= 4*1024**2, "Margen")
        _check(counters is None or counters == values, "Presión, reclamación o swap")
        counters = values
    for left, right in pairwise(rows):
        dt, wall = right["t"]-left["t"], right["wall"]-left["wall"]
        _check(0 < dt <= 3*SECOND and wall > 0 and abs(wall-dt) < SECOND//10, "Hueco o deriva")
    return dict(samples=len(rows), minimum_free_kib=min(r["memory"]["MemFree"] for r in rows),
                max_gap_ns=max(y["t"]-x["t"] for x, y in pairwise(rows)),
                dispatch_allowed=False, authority_verified=False)
