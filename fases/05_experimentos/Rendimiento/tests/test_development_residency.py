"""Contratos de análisis de trazas. No se importa el despachador."""
from hashlib import sha256

import pytest

from src.tfg_phase0.development_residency import (
    GIB, LIMITS, WINDOW_NS, assess_resource_history, same_round_proposal, scan_same_round,
)


def digest(value):
    return sha256(str(value).encode()).hexdigest()


def row(i, model="dq_pilot", slot="dq-q1-slot1"):
    start = i * 120_000_000_000
    return dict(model=model, series="run", case="C", key=digest(("key", i)), release=digest(("release", i)),
                monitor_sha=digest(("monitor", i)), revision="model", result="SUCCEEDED", limit=LIMITS[model] * GIB,
                samples=35, missing_samples=0, guard=["OK"], timeout=300, psi={"some": 0, "full": 0},
                sample_cgroup=2*GIB, sample_rss=15*GIB, peak_recorded=2*GIB,
                host_min=79*GIB, host_initial=82*GIB, interval=[start+WINDOW_NS, start+100_000_000_000],
                duration=dict(dq_start_to_mapping=9), slot=slot,
                stability=[dict(begin=start, end=start+WINDOW_NS, width_ns=WINDOW_NS, lease_state=digest(i),
                                verdict="pass_clean", wait_seconds=38, native_preflight_seconds=4)],
                dq=dict(identity=digest("prefix"), request=digest(("request", i)), catalog=False, local_veto=True,
                        prior="semantic" if slot.endswith("slot2") else None,
                        decoder=dict(automatic_retries=0, do_sample=False, eos_token_ids=[151645, 151643],
                                     fallbacks=0, max_new_tokens=1024, num_beams=1, pad_token_id=151643,
                                     repetition_penalty=1.05, use_cache=True)))


def history():
    stages = [(name, slot) for n in range(3)
              for name, slot in [("qwen", f"E{n}"), ("dq_pilot", f"dq-q{n+1}-slot1")]]
    stages += [("qwen", "E3"), ("review", "r"), ("crosstext2loc", "E3")]
    return {"minimum": 40*GIB, "rows": [row(i, *stage) for i, stage in enumerate(stages, 1)]}


def test_conditional_path_does_not_double_count_wait_or_credit_idle_before_e0():
    value = assess_resource_history(history())
    assert value["simulation_only"] and not value["dispatch_allowed"] and value["new_calls"] == 0
    section = value["critical_sections"]["run/C"]
    assert section["measured_lease_s"] == 280 and section["mandatory_following_windows_s"] == 360
    assert section["measured_plus_windows_s"] == 640 and section["excess_s"] == 40
    assert not section["actual_end_to_end"]
    combos = value["combinations"]
    assert len(combos) == 11 and not any(c["qualified_for_combined_execution"] for c in combos)
    assert all(c["review_isolation"] for c in combos if c["within_arithmetic_budget"])
    assert combos[0]["residual"] == -22 * GIB


@pytest.mark.parametrize("field,value", [
    ("key", digest(("key", 2))), ("release", digest(("release", 2))),
    ("release", digest(("key", 2))), ("monitor_sha", digest(("monitor", 2))),
    ("limit", 0), ("interval", [1, 1]), ("interval", [1, 500_000_000_000]),
    ("host_min", 0), ("host_initial", None), ("samples", 0), ("missing_samples", 1),
    ("stability", []), ("stability", row(2)["stability"]),
])
def test_bad_trace_blocks_estimate(field, value):
    data = history()
    data["rows"][0][field] = value
    with pytest.raises(ValueError):
        assess_resource_history(data)


def test_partial_history_is_never_counted_as_a_complete_section():
    data = history()
    data["rows"].pop(0)
    assert not assess_resource_history(data)["critical_sections"]
    data["minimum"] = 39*GIB
    with pytest.raises(ValueError):
        assess_resource_history(data)


def test_only_consecutive_sibling_requests_without_review_are_candidates():
    a, b = row(1), row(3, slot="dq-q1-slot2")
    proposal = same_round_proposal(a, b)
    assert not proposal["dispatch_allowed"] and proposal["issued_permissions"] == 0
    assert proposal["requires_new_contract"] and proposal["measured_gain_s"] is None
    assert proposal["independent_caps"] == [dict(launches=1, tokens=1024, timeout_s=300)] * 2
    assert scan_same_round([b, a])["matching"] == [proposal]
    assert not scan_same_round([a, row(2, "review", "r"), b])["matching"]
    a["dq"]["local_veto"] = False
    assert len(scan_same_round([a, b])["blocked"]) == 1


@pytest.mark.parametrize("field,value", [
    ("model", "qwen"), ("revision", "other"), ("case", "A"), ("series", "v2"),
    ("key", digest(("key", 1))), ("release", digest(("release", 1))), ("monitor_sha", digest(("monitor", 1))),
    ("slot", "dq-q2-slot2"), ("result", "STOPPED_MEMORY"), ("result", "INVALID_QUESTION"),
    ("interval", [1, 2]), ("interval", [300_000_000_000, 610_000_000_000]),
    ("timeout", 301), ("guard", ["WARNING"]), ("missing_samples", 1), ("samples", 0),
    ("psi", {"some": 1, "full": 0}), ("host_min", 39*GIB), ("sample_cgroup", 33*GIB),
    ("peak_recorded", None), ("limit", 33*GIB), ("stability", row(1)["stability"]),
    ("stability.0.width_ns", WINDOW_NS+1), ("stability.0.begin", 1), ("stability.0.verdict", "blocked"),
    ("dq.identity", digest("other")), ("dq.request", digest(("request", 1))), ("dq.catalog", True),
    ("dq.prior", "invalid"), ("dq.decoder.automatic_retries", 1), ("dq.decoder.max_new_tokens", 2048),
    ("dq.decoder.fallbacks", 1), ("dq.decoder.num_beams", True), ("dq.decoder.do_sample", True),
    ("dq.decoder.use_cache", False), ("dq.decoder.eos_token_ids", []), ("dq.decoder.other", 1),
])
def test_incompatible_children_never_qualify(field, value):
    a, b = row(1), row(2, slot="dq-q1-slot2")
    target = b
    *path, key = field.split(".")
    for step in path:
        target = target[int(step) if step.isdigit() else step]
    target[key] = value
    with pytest.raises(ValueError):
        same_round_proposal(a, b)
