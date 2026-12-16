"""Contratos de comparación sin supervisor ni credenciales."""
from copy import deepcopy

import pytest

from scripts.development_dq_headroom import FREE_KIB, SIGNALS, reasons
from src.tfg_phase0.development_round_trial import compare, proposal, SECOND, GIB
from src.tfg_phase0.dialogue_text_blocks import digest


def test_free_memory_and_reclaim_cannot_replace_stability():
    rows = [dict(t=i * 2 * SECOND, memory=dict(MemFree=FREE_KIB, SwapTotal=1, SwapFree=0),
                 psi=dict(some=0, full=0), counters=dict.fromkeys(SIGNALS, 0)) for i in range(31)]
    now = rows[-1]["t"]
    assert reasons(rows, now) == []
    assert reasons(rows[1:], now) == ["incomplete"]
    assert reasons(rows, now + 4*SECOND) == ["stale"]
    assert reasons(rows[:4]+rows[5:], now) == ["gap"]
    rows[2]["memory"]["MemFree"] -= 1
    rows[3]["psi"]["some"] += 1
    rows[8]["counters"]["pgscan_kswapd"] += 1
    assert reasons(rows, now) == ["free", "pgscan_kswapd", "some"]


def fixture():
    control = dict(round=1, ct2l_physical=True, ground_truth_used=False, clean_text=True,
                   attempt=1, positions=35, counts=[1671, 50, 10], operations=list(map(digest, range(3))))
    for key in ("profile", "prefix", "assets", "text", "tokens", "ranking", "reserve", "panel",
                "ordered_photos", "prompt", "decoder", "literal", "admission"):
        control[key] = digest(key)
    plan = proposal(control)
    record = dict(proposal=digest(plan), mode="simulation", session=digest("s"), clock=digest("test"),
                  host="GB10", continuous=True, trace=digest("trace"), ground_truth_used=False,
                  max_gap_ns=2*SECOND, warning=False, monitor_loss=False, begin_ns=SECOND,
                  end_ns=300*SECOND, children=[])
    parent = record["proposal"]
    for i, step in enumerate(plan["sequence"]):
        child = dict(step=step, parent=parent, session=record["session"], clock=record["clock"],
                     begin_ns=(5+i*90)*SECOND, release_ns=(45+i*90)*SECOND, output=step["expected"],
                     physical=True, status="SUCCEEDED", invocations=1, minimum_available=80*GIB, peak=2*GIB)
        for k in ("operation", "terminal", "monitor", "release", "preflight", "postflight"):
            child[k] = digest([k, i])
        for k in ("lease_exclusive", "watchdog", "monitor_ok", "unloaded", "no_processes",
                  "cuda_clear", "cgroup_removed", "window_valid", "isolation"):
            child[k] = True
        record["children"].append(child)
        parent = child["release"]
    record["final_release"] = parent
    return control, record


def test_comparison_has_no_execution_authority():
    control, record = fixture()
    result = compare(control, record, control_sha256=digest(control), record_sha256=digest(record))
    assert result["compatible"] and not any(result[k] for k in (
        "certifies_composition", "authority_verified", "dispatch_allowed", "certifies_latency"))
    with pytest.raises(ValueError):
        compare(control, record, control_sha256=digest(control), record_sha256=digest("other"))
    with pytest.raises(ValueError):
        proposal({**control, "ct2l_physical": False})
    for key, wrong in (("cuda_clear", False), ("begin_ns", 30*SECOND), ("invocations", 2),
                       ("output", digest("different")), ("parent", digest("other")),
                       ("operation", control["operations"][1]), ("peak", 25*GIB)):
        other = deepcopy(record)
        other["children"][1][key] = wrong
        with pytest.raises(ValueError):
            compare(control, other, control_sha256=digest(control), record_sha256=digest(other))
    for key, value in (("end_ns", 1082*SECOND), ("warning", True), ("max_gap_ns", 4*SECOND)):
        other = {**record, key: value}
        with pytest.raises(ValueError):
            compare(control, other, control_sha256=digest(control), record_sha256=digest(other))


@pytest.mark.parametrize("count", range(4))
def test_interrupted_round_only_keeps_released_prefix(count):
    from src.tfg_phase0.development_round_trial import interruption

    control, record = fixture()
    del record["children"][count:]
    record["final_release"] = record["children"][-1]["release"] if count else record["proposal"]
    stop = dict(parent=record["final_release"], at_ns=260*SECOND, receipt=digest("stop"),
                session=record["session"], clock=record["clock"], drained=True, lease_free=True,
                cuda_clear=True, cgroups_gone=True, children_reconciled=True, revoked=True,
                in_flight=False, published=False)
    record["interruption"] = stop

    def audit(row, fn=interruption):
        return fn(control, row, control_sha256=digest(control), record_sha256=digest(row))

    result = audit(record)
    assert result["completed"] == count and not result["dispatch_allowed"]
    assert result["next_component"] == ("qwen", "crosstext2loc", "dq_pilot", "review")[count]
    assert result["requires_new_authority"] and not result["residency_allowed"]
    with pytest.raises(ValueError):
        audit(record, compare)
    for k, v in (("parent", digest("stale")), ("receipt", control["operations"][1]),
                 ("at_ns", 239*SECOND), ("published", True), ("in_flight", True),
                 ("revoked", False), ("lease_free", False), ("children_reconciled", False),
                 ("drained", False), ("cuda_clear", False), ("cgroups_gone", False)):
        with pytest.raises(ValueError):
            audit({**record, "interruption": {**stop, k: v}})
    with pytest.raises(ValueError):
        audit({**record, "monitor_loss": True})


def test_kernel_peak_needs_matching_cgroup_and_final_read():
    from src.tfg_phase0.development_round_trial import verify_peak

    _, record = fixture()
    child = record["children"][1]
    samples = [dict(monotonic_ns=child["begin_ns"]+1, current=GIB, device=4, inode=31,
                    operation=child["operation"])]
    child["monitor"] = digest(samples)
    receipt = dict(source="memory.peak", at_ns=child["release_ns"]-1, device=4, inode=31, peak=2*GIB,
                   operation=child["operation"], monitor=child["monitor"], after_exit=True, before_removal=True)
    verify_peak(samples, child, receipt, receipt_sha256=digest(receipt))
    for key, value in (("inode", 30), ("device", 1), ("source", "memory.current"), ("operation", digest("old")),
                       ("monitor", digest("foreign")), ("peak", True), ("peak", 0), ("peak", 25*GIB),
                       ("after_exit", False), ("before_removal", False), ("at_ns", child["release_ns"])):
        wrong = {**receipt, key: value}
        with pytest.raises(ValueError):
            verify_peak(samples, child, wrong, receipt_sha256=digest(wrong))
    samples[0]["current"] = 3*GIB
    receipt["monitor"] = child["monitor"] = digest(samples)
    with pytest.raises(ValueError):
        verify_peak(samples, child, receipt, receipt_sha256=digest(receipt))


def test_telemetry_covers_the_entire_gap_and_both_clocks():
    from src.tfg_phase0.development_round_trial import verify_transitions

    rows = [dict(wall=i*SECOND, t=i*SECOND, memory=dict(MemFree=FREE_KIB, MemAvailable=40*1024**2,
                 SwapFree=1, SwapTotal=100), psi=dict(some=1, full=2), counters=dict.fromkeys(SIGNALS, 0))
            for i in range(10, 20, 2)]

    def check(series):
        return verify_transitions(series, start=11*SECOND, end=17*SECOND, expected_digest=digest(series),
                                  floor=40*GIB)

    assert not check(rows)["dispatch_allowed"]
    for bad in (rows[1:], rows[:-1], rows[:1]+rows[2:], list(reversed(rows))):
        with pytest.raises(ValueError):
            check(bad)
    for group, key in (("psi", "full"), ("memory", "SwapFree"), ("memory", "MemAvailable"),
                       ("memory", "MemFree"), ("counters", "pswpout")):
        bad = deepcopy(rows)
        bad[2][group][key] -= 1
        with pytest.raises(ValueError):
            check(bad)
    rows[2]["t"] += SECOND//10
    with pytest.raises(ValueError):
        check(rows)


def test_composed_record_requires_raw_transition_and_kernel_peak():
    control, record = fixture()
    record["mode"] = "composed"

    def audit():
        return compare(control, record, control_sha256=digest(control), record_sha256=digest(record))

    with pytest.raises(ValueError, match="Traza del host"):
        audit()
    rows = [dict(wall=(i+500)*SECOND, t=i*SECOND, memory=dict(MemFree=FREE_KIB, MemAvailable=40*1024**2,
                 SwapFree=1, SwapTotal=100), psi=dict(some=1, full=2), counters=dict.fromkeys(SIGNALS, 0))
            for i in range(1, 302, 2)]
    record.update(trace=digest(rows), host_samples=rows)
    with pytest.raises(ValueError, match="Falta el pico"):
        audit()
    ct = record["children"][1]
    ct["samples"] = [dict(monotonic_ns=ct["begin_ns"]+1, current=GIB, device=4, inode=31,
                          operation=ct["operation"])]
    ct["monitor"] = digest(ct["samples"])
    ct["peak_receipt"] = dict(source="memory.peak", at_ns=ct["release_ns"]-1, device=4, inode=31,
                              peak=ct["peak"], operation=ct["operation"], monitor=ct["monitor"],
                              after_exit=True, before_removal=True)
    ct["peak_sha256"] = digest(ct["peak_receipt"])
    with pytest.raises(ValueError, match="Traza"):
        audit()
    for first, last in zip(record["children"], record["children"][1:]):
        last["transition_sha256"] = digest([r for r in rows if first["release_ns"] <= r["t"] <= last["begin_ns"]])
    assert not audit()["certifies_composition"]
    ct["peak_receipt"]["inode"] += 1
    with pytest.raises(ValueError, match="Origen del pico"):
        audit()
