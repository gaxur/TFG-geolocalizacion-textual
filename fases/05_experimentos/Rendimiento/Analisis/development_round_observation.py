"""Cotejo retrospectivo de los huecos entre custodias. Sin acceso al supervisor.

La señal de host incluye otros procesos. No sustituye a los monitores por
operación ni permite decidir si un cambio de custodia sería seguro.
"""
from bisect import bisect_left, bisect_right
from itertools import pairwise

from src.tfg_phase0.development_residency import GIB, LIMITS
from src.tfg_phase0.development_round_handoff import assess_round
from src.tfg_phase0.dialogue_text_blocks import digest


def _require(ok):
    if not ok:
        raise ValueError("Serie de memoria o transición de desarrollo incoherente")


class HostHistory:
    """Conserva el intervalo exterior completo, sin interpolar entre muestras."""

    def __init__(self, rows):
        self.rows = tuple(rows)
        self.times = tuple(r["measured_at_ns"] for r in self.rows)
        _require(len(self.times) >= 2 and all(type(t) is int and t > 0 for t in self.times))
        _require(all(a < b for a,b in pairwise(self.times)))

    def span(self, start, end):
        _require(type(start) is int and type(end) is int and 0 < start < end)
        lo = bisect_right(self.times, start) - 1
        hi = bisect_left(self.times, end)
        if lo < 0 or hi >= len(self.times):
            return {"complete": False, "reason": "outside_trace"}
        rows = self.rows[lo:hi+1]
        if any("error" in r or type(r["read_ns"]) is not int or not 0 <= r["read_ns"] <= 2_000_000_000
               for r in rows):
            return {"complete": False, "reason": "missing_sample"}
        for a,b in pairwise(rows):
            monotonic = b["t"] - a["t"]
            wall = b["measured_at_ns"] - a["measured_at_ns"]
            if not (0 < monotonic <= 3_000_000_000 and wall <= 3_000_000_000
                    and abs(monotonic-wall) <= 100_000_000):
                return {"complete": False, "reason": "cadence_or_clock"}
        for r in rows:
            _require(len(r["counters"]) == 5)
            _require(all(type(v) is int and v >= 0 for v in (
                *r["counters"], r["available"], r["swap"], r["some"]["total_us"], r["full"]["total_us"])))
            for name in ("some","full"):
                avg = r[name]["avg10"]
                _require(type(avg) in (float, int) and 0 <= avg <= 100)
        totals = [[*r["counters"], r["some"]["total_us"], r["full"]["total_us"]] for r in rows]
        _require(all(x <= y for a,b in pairwise(totals) for x,y in zip(a,b,strict=True)))
        memory = [r["available"] for r in rows]
        delta = [y-x for x,y in zip(totals[0], totals[-1], strict=True)]
        peak = max(r[name]["avg10"] for r in rows for name in ("some", "full"))
        changes = dict(psi_total=any(delta[-2:]), psi_avg=peak >= 0.1, vmstat=any(delta[:-2]),
                       swap=any(r["swap"] != rows[0]["swap"] for r in rows),
                       floor=min(memory) < 40*GIB, spread=max(memory)-min(memory) > GIB)
        return dict(complete=True, first=lo, last=hi, samples=len(rows), minimum=min(memory),
                    spread=max(memory)-min(memory), some_us=delta[-2], full_us=delta[-1],
                    max_avg10=peak, observations=[key for key, changed in changes.items() if changed],
                    trace_sha256=digest(rows))


def describe_cycle(row, *, host, history, timings, receipts, series, profile, expected_digest):
    """Reconstruye un ensayo a partir de originales ya sellados, nunca lo lanza."""
    _require(expected_digest == digest(row))
    result = assess_round(row, series=series, history=history, timings=timings,
                          receipts=receipts, profile=profile)
    keys = result.pop("distinct_operations")
    _require(len(set(keys)) == len(keys))
    ops = [receipts[k] for k in keys]
    for key, op in zip(keys, ops, strict=True):
        _require(op["key"] == key and op["limit"] == LIMITS[op["model"]]*GIB)
        _require(type(op["samples"]) is int and op["samples"] > 0)
        _require(all(type(t) is int for t in op["interval"]) and 0 < op["interval"][0] < op["interval"][1])
        if op["model"] == "dq_pilot":
            decoder = op["dq"]["decoder"]
            _require(decoder["do_sample"] is False and decoder["max_new_tokens"] == 1024
                     and decoder["num_beams"] == 1 and decoder["automatic_retries"] == decoder["fallbacks"] == 0)
    whole = host.span(ops[0]["interval"][0], ops[-1]["interval"][1])
    gaps = []
    for a,b in pairwise(ops):
        left, right = a["interval"][1], b["interval"][0]
        gaps.append(dict(previous=a["model"], following=b["model"], elapsed_ns=right-left,
                         samples=host.span(left, right) if left < right else {"complete":False, "reason":"no_gap"}))
    # El revisor no forma parte del ciclo. Una proyección o un reintento
    # pertenecen a otro protocolo. Nunca se simulan como cargas físicas.
    proposal = None
    if result["direct"]:
        q, ct, dq = ops[:3]
        _require([r["model"] for r in (q,ct,dq)] == ["qwen", "crosstext2loc", "dq_pilot"])
        observed = host.span(q["interval"][0], dq["interval"][1])
        links = (row["prefix"], digest(row["qwen"]), digest([row["ct2l"], row["panel"]]))
        steps = []
        for op, origin in zip((q,ct,dq), links, strict=True):
            steps.append(dict(operation=op["key"], stage=op["model"], input_evidence=origin,
                              release=op["release"], monitor=op["monitor_sha"], max_seconds=op["timeout"],
                              memory_bytes=op["limit"], max_invocations=1))
        proposal = dict(steps=steps, observations=observed, review_separate=ops[-1]["key"],
                        sum_child_limits_s=sum(r["max_seconds"] for r in steps),
                        duration_ns=dq["interval"][1]-q["interval"][0],
                        sequential_cap_bytes=max(r["memory_bytes"] for r in steps),
                        missing=["issuer_contract", "total_timeout_and_drain",
                                 "verified_unload_between_children", "equivalent_continuous_protection"])
    return dict(**result, session=row["session"], profile=profile, prefix=row["prefix"],
                original_sha256=expected_digest, observed_including_review=whole, gaps=gaps,
                sequential_proposal=proposal, issued=0, dispatch_allowed=False, residency_allowed=False)
