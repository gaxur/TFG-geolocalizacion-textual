"""Comprobaciones de los intervalos observados. Nunca se emiten preflights."""
import pytest

from importlib import import_module

HostHistory = import_module("fases.05_experimentos.Rendimiento.Analisis.development_round_observation").HostHistory


def samples():
    return [dict(t=i*2_000_000_000, measured_at_ns=i*2_000_000_000+100, read_ns=10,
                 available=75*2**30, counters=[0]*5, swap=0,
                 some=dict(avg10=0.0, total_us=30), full=dict(avg10=0.0, total_us=10))
            for i in range(1,6)]


def test_host_psi_increment_without_avg_alert():
    rows = samples()
    rows[-1]["full"]["total_us"] += 1
    result = HostHistory(rows).span(2_900_000_000,8_000_000_101)
    assert result["samples"] == 5 and result["observations"] == ["psi_total"]
    assert result["full_us"] == 1 and result["max_avg10"] == 0


def test_no_interpolation_or_counter_reset():
    rows = samples()
    start,end = rows[0]["measured_at_ns"], rows[-1]["measured_at_ns"]
    assert not HostHistory(rows).span(start-1, end)["complete"]
    assert not HostHistory(rows).span(start, end+1)["complete"]
    assert not HostHistory(rows[:2]+rows[3:]).span(start, end)["complete"]
    rows[2]["error"]="missing"
    assert not HostHistory(rows).span(start,end)["complete"]
    rows[2].pop("error")
    rows[2]["some"]["total_us"] = 0
    with pytest.raises(ValueError):
        HostHistory(rows).span(start,end)


def test_host_signals_are_distinct():
    rows = samples()
    rows[1]["swap"] += 1
    rows[2]["available"] = 39*2**30
    rows[-1]["counters"][3] += 1
    rows[-1]["some"]["avg10"] = 0.1
    observed = HostHistory(rows).span(rows[0]["measured_at_ns"],rows[-1]["measured_at_ns"])
    assert set(observed["observations"]) == {"psi_avg","vmstat","swap","floor","spread"}
