"""Cotejo local de una propuesta C3 E1 contra el control ordinario. Sin despacho."""
from collections import Counter
import json
from pathlib import Path
import sys

from scripts.development_dq_headroom import reasons
from src.tfg_phase0.development_round_trial import proposal, SECOND
from src.tfg_phase0.dialogue_text_blocks import digest


def require(ok, label):
    if not ok:
        raise ValueError(f"Referencia de desarrollo incompatible en {label}")


def check(folder):
    def read(name):
        return json.loads((folder / name).read_bytes())

    control = read("control-e1.json")
    request = read("solicitud-ronda.json")
    plan = proposal(control)
    require(control["round"] == 1 and request["control_sha256"] == digest(control), "control")
    require(digest(plan) == request["proposal_sha256"] == digest(request["proposal"])
            == "de606e05d056fb35f0519bd82b0abd4be40acb33e479417ed325c13e6ce9d4fd", "propuesta")
    require(request["dispatch_allowed"] is False and request["issued"] == 0, "alcance")
    ref = request["reference"]
    require(ref["mode"] == "ordinary" and 0 < ref["max_gap_s"] <= 3, "supervisión")
    require(ref["psi_delta"] == {"some": 0, "full": 0}, "presión")
    stages = ref["verified"]
    require([row["key"] for row in stages] == control["operations"], "identidades")
    require(len({row[k] for row in stages for k in ("release", "monitor_sha", "key")}) == 9, "duplicado")
    previous = None
    gaps, missing = [], []
    for row, step in zip(stages, plan["sequence"], strict=True):
        begin, end = row["interval"]
        require(row["model"] == step["component"] and 0 < end-begin <= step["max_s"]*SECOND, "etapa")
        require(row["samples"] > 0 and 0 < row["sample_cgroup"] <= step["memory_max"], "muestreo")
        if row["peak_recorded"] is None:
            missing.append(step["component"])
        else:
            require(row["sample_cgroup"] <= row["peak_recorded"] <= step["memory_max"], "pico")
        if previous is not None:
            require(previous <= begin, "solape")
            gaps.append((begin - previous)/SECOND)
        previous = end
    elapsed = (previous-stages[0]["interval"][0])/SECOND
    require(abs(elapsed-ref["seconds"]) < 1e-6 and elapsed <= plan["total_s"]-plan["drain_reserved_s"], "ciclo")

    # Estas ventanas se solapan. Solo caracterizan el margen adicional, sin inferir
    # la disponibilidad de StageLease a partir de contadores del host.
    rows = [json.loads(line) for line in (folder / "margen.jsonl").read_bytes().splitlines()]
    issues = Counter()
    clean = windows = start = 0
    for i, row in enumerate(rows):
        if row["t"]-rows[0]["t"] < 60*SECOND:
            continue
        while row["t"]-rows[start+1]["t"] >= 60*SECOND:
            start += 1
        blockers = reasons(rows[start:i+1], row["t"])
        windows += 1
        clean += not blockers
        issues.update(blockers)
    require(windows > 0, "traza")
    return dict(control=plan["control"], mode=ref["mode"], gaps_s=gaps, elapsed_s=elapsed,
                missing_peak=missing, samples=len(rows), rolling_windows=windows, margin_only_clean=clean,
                reasons=dict(issues), dispatch_allowed=False, residency_allowed=False, certified=False)


if __name__ == "__main__":
    print(json.dumps(check(Path(sys.argv[1])), indent=2))
