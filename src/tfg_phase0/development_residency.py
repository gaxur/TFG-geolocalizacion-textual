"""Calificación pasiva de recursos del desarrollo exterior. Sin puerto de ejecución."""
from collections import Counter, defaultdict
from itertools import combinations, pairwise
import re
from statistics import median

GIB = 2 ** 30
LIMITS = {"qwen": 32, "dq_pilot": 32, "crosstext2loc": 24, "review": 4}
WINDOW_NS = 60_000_000_000


def _check(rule, message):
    if not rule:
        raise ValueError(message)


def _ns(row):
    a, b = row["interval"]
    _check(type(a) is type(b) is int and 0 < a < b, "Reloj de StageLease incompatible")
    return b - a


def _valid_window(w):
    return (w["verdict"] == "pass_clean" and all(type(w[k]) is int for k in ("begin", "end", "width_ns"))
            and w["begin"] > 0 and WINDOW_NS <= w["width_ns"] == w["end"]-w["begin"] <= 63_000_000_000
            and isinstance(w["lease_state"], str) and re.fullmatch(r"[a-f0-9]{64}", w["lease_state"]) is not None)


def _span(data):
    return [min(data), median(data), max(data)] if data else None


def _aggregate(rows):
    costs = defaultdict(list)
    for row in rows:
        if row["result"] == "SUCCEEDED":
            for key, value in row["duration"].items():
                if value is not None:
                    costs[key].append(value)
            for block in row["stability"]:
                if block["verdict"] == "pass_clean":
                    for field in ("wait_seconds", "native_preflight_seconds"):
                        if block[field] is not None:
                            costs[field].append(block[field])
    return dict(count=len(rows), statuses=dict(Counter(r["result"] for r in rows)),
                samples=sum(r["samples"] for r in rows),
                missing_samples=sum(r.get("missing_samples", 0) for r in rows),
                psi_changes=sum(bool(any(r["psi"].values())) for r in rows),
                revisions=sorted({r["revision"] for r in rows}),
                observations={k: _span([r[k] for r in rows if r[k] is not None])
                              for k in ("host_initial", "host_min", "sample_cgroup", "sample_rss", "peak_recorded")},
                seconds={key: _span(vals) for key, vals in sorted(costs.items())})


def critical_section(rows):
    """Descompone leases físicos y estabilidad sin sumar de nuevo las esperas observadas.

    El primer E0 puede aprovechar una ventana anterior. Cada ventana posterior
    exige StageLease libre y una generación de custodia constante. No se asigna
    el coste de entrada de la persona ni el tiempo entre etapas a los modelos.
    """
    required = [(m, slot) for n in range(4) for m, slot in
                ([("qwen", f"E{n}"), ("dq_pilot", f"dq-q{n+1}-slot1")] if n < 3 else [("qwen", "E3")])]
    selected = [r for r in rows if (r["model"], r["slot"]) in required]
    if len(selected) < len(required):
        return None
    selected.sort(key=lambda r: r["interval"][0])
    _check([(r["model"], r["slot"]) for r in selected] == required, "Etapas incompletas o duplicadas")
    windows = []
    for row in selected:
        good = [w for w in row["stability"] if w["verdict"] == "pass_clean"]
        _check(len(good) == 1, "Ventana no acreditada")
        w, = good
        _check(_valid_window(w),
               "Duración de la evidencia de estabilidad inválida")
        windows.append(w)
    _check(len({w["lease_state"] for w in windows}) == len(windows)
           and all(a["end"] < b["begin"] for a, b in pairwise(windows)), "Ventana solapada o reutilizada")
    measured = sum(map(_ns, selected)) / 1e9
    minimum = (len(windows) - 1) * WINDOW_NS / 1e9
    return dict(operations=[r["key"] for r in selected], measured_lease_s=measured,
                mandatory_following_windows_s=minimum, measured_plus_windows_s=measured + minimum,
                excess_s=measured + minimum - 600, fallback_stop=any(r["result"] == "STOPPED_MEMORY" for r in selected),
                actual_end_to_end=False)


def assess_resource_history(data):
    """Compara techos completos sin imputar como libre una página compartida o ya mapeada."""
    rows = data["rows"]
    _check(type(data["minimum"]) is int and data["minimum"] == 40 * GIB, "Política no cotejada")
    for field in ("key", "release", "monitor_sha"):
        values = [r[field] for r in rows]
        _check(len(set(values)) == len(rows) and all(isinstance(s, str) and re.fullmatch(r"[a-f0-9]{64}", s) for s in values),
               "Uso repetido o sin identidad de la telemetría")
    _check(len({r[k] for k in ("key", "release", "monitor_sha") for r in rows}) == 3*len(rows),
           "Huella compartida entre operaciones y evidencias")
    ordered = sorted(rows, key=lambda r: r["interval"][0])
    _check(all(a["interval"][1] <= b["interval"][0] for a, b in pairwise(ordered)),
           "Operaciones físicas solapadas")
    by_model, groups = defaultdict(list), defaultdict(list)
    for r in ordered:
        _ns(r)
        model = r["model"]
        _check(model in LIMITS and r["limit"] == LIMITS[model] * GIB, "Techo distinto del contrato")
        _check(type(r["host_initial"]) is int and r["host_initial"] > 0
               and type(r["host_min"]) is int and 0 < r["host_min"] <= r["host_initial"],
               "Muestra de memoria de host incompleta")
        _check(type(r["samples"]) is int and r["samples"] > 0 and not (r.get("missing_samples", 0) and r["result"] == "SUCCEEDED"),
               "Telemetría incompleta en una operación declarada satisfactoria")
        by_model[model].append(r)
        groups[r["series"], r["case"]].append(r)
    _check(set(by_model) == set(LIMITS), "Perfil incompleto")
    minimum = min(r["host_initial"] for r in rows if r["host_initial"] is not None)
    pairs = []
    for size in range(2, len(LIMITS) + 1):
        for names in combinations(LIMITS, size):
            reserve = sum(LIMITS[name] * GIB for name in names)
            margin = minimum - data["minimum"] - reserve
            pairs.append(dict(models=list(names), combined_caps=reserve, residual=margin,
                              within_arithmetic_budget=margin >= 0, review_isolation="review" in names,
                              qualified_for_combined_execution=False))
    return dict(operations=len(rows), host_floor=data["minimum"], minimum_initial=minimum,
                by_model={k: _aggregate(v) for k, v in sorted(by_model.items())},
                combinations=pairs, critical_sections={"/".join(k): result for k, v in sorted(groups.items())
                                                      if (result := critical_section(v)) is not None},
                simulation_only=True, dispatch_allowed=False, new_calls=0)


def same_round_proposal(first, second):
    """Cotejo contrafactual, nunca una orden. No importa ni emite autorizaciones.

    Una redacción y su reintento tras rechazo estructural local. El catálogo,
    el revisor, una parada técnica y cualquier cambio de prefijo cierran el grupo.
    """
    _check(first["model"] == second["model"] == "dq_pilot", "Modelo o revisor ajeno a DQ")
    a, b = first["dq"], second["dq"]
    match = re.fullmatch(r"dq-q([123])-slot1", first["slot"])
    _check(match and second["slot"] == f"dq-q{match[1]}-slot2", "Ranuras no consecutivas")
    _check(a["local_veto"] is True and a["prior"] is None and b["prior"] == "semantic",
           "Falta un rechazo estructural que no requiera revisión aislada")
    _check(first["series"] == second["series"] and first["case"] == second["case"]
           and a["identity"] == b["identity"] and re.fullmatch(r"[a-f0-9]{64}", a["identity"])
           and first["revision"] == second["revision"] and first["interval"][1] <= second["interval"][0],
           "Cambió la sesión, el contexto, el modelo o el orden")
    _check(a["decoder"] == b["decoder"], "Decodificadores diferentes")
    fingerprints = set()
    for r in (first, second):
        for value in (r["key"], r["release"], r["monitor_sha"], r["dq"]["request"]):
            _check(re.fullmatch(r"[a-f0-9]{64}", value) and value not in fingerprints, "Identidad repetida")
            fingerprints.add(value)
        d = r["dq"]["decoder"]
        expected = {"automatic_retries": 0, "do_sample": False, "eos_token_ids": [151645, 151643],
                    "fallbacks": 0, "max_new_tokens": 1024, "num_beams": 1, "pad_token_id": 151643,
                    "repetition_penalty": 1.05, "use_cache": True}
        _check(r["dq"]["catalog"] is False and expected == d
               and all(type(d[k]) is type(v) for k, v in expected.items()),
               "Presupuesto o modo ajeno al contraste")
        _check(r["limit"] == 32 * GIB and r["timeout"] == 300 and _ns(r) <= 300_000_000_000,
               "Límite fuera de perfil")
        _check(r["result"] == "SUCCEEDED" and r["guard"] == ["OK"] and r["samples"] > 0 and not r["missing_samples"]
               and r["psi"] == {"some": 0, "full": 0} and r["host_min"] >= 40 * GIB
               and 0 < r["sample_cgroup"] <= r["limit"] and r["peak_recorded"] is not None
               and 0 < r["peak_recorded"] <= r["limit"], "Parada, presión o telemetría incompleta")
        _check(len(r["stability"]) == 1 and _valid_window(r["stability"][0]), "Ventana no acreditada")
    _check(first["stability"][0]["lease_state"] != second["stability"][0]["lease_state"]
           and first["stability"][0]["end"] < second["stability"][0]["begin"],
           "Mismo crédito de estabilidad")
    return {"case":first["case"], "round":int(match[1]), "source_keys":[first["key"], second["key"]],
            "independent_caps":[{"launches":1,"tokens":1024,"timeout_s":300} for _ in range(2)],
            "historical_second_wait_s":second["stability"][0]["wait_seconds"],
            "historical_second_mapping_s":second["duration"]["dq_start_to_mapping"],
            "simulation_only":True, "measured_gain_s":None, "dispatch_allowed":False,
            "requires_new_contract":True, "issued_permissions":0}


def scan_same_round(rows):
    pairs, rejected = [], []
    ordered = sorted(rows, key=lambda x:x["interval"][0])
    for i, second in enumerate(ordered):
        if second["model"] != "dq_pilot" or not second["slot"].endswith("-slot2"):
            continue
        try:
            _check(i > 0, "Falta el primer intento")
            pairs.append(same_round_proposal(ordered[i-1], second))
        except ValueError as exc:
            rejected.append({"key":second["key"],"reason":str(exc)})
    return {"matching":pairs, "blocked":rejected, "dispatch_allowed":False}
