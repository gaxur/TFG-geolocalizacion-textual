"""Contrasta tiempos físicos y recuperaciones V05. Solo lee mediciones de desarrollo.

Los escenarios de coste cero son cotas aritméticas en la traza observada.
No predicen trayectorias alternativas ni habilitan residencia o despachos.
"""
import argparse
from collections import Counter
import hashlib
import json
from math import isclose, isfinite
from pathlib import Path
from uuid import UUID


def require(condition, label):
    if not condition:
        raise ValueError(f"Medición de desarrollo incoherente en {label}")


def seconds(value):
    require(type(value) in (float, int) and isfinite(value) and value >= 0, "duración")
    return value


def intervals(run, occupation):
    """Solo agrupa despachos DQ consecutivos de la misma ronda en el mismo UUID."""
    require(run["fixture"] == occupation["case"] and run["status"] == occupation["status"], "caso")
    require(run["arm"] == "V05" and not run["exact_dq"]
            and all(row["exact"] is False for row in run["ct2l"]), "ejecución física")
    total = run["registration_to_chromium_top10_seconds"]
    complete = run["status"] == "completed"
    require(run["status"] in {"stopped", "completed"} and total == occupation["total"]
            and complete == (total is not None), "terminal")
    if complete:
        require(seconds(total) > 0 and len(run["ct2l"]) == 4 and len(run["questions"]) == 3, "E3")
    require(occupation["exclusive_renewals_allowed"] == 0, "contrato de residencia")
    records = {x["operation"]: x for x in run["dispatches"]}
    require(len(records) == len(run["dispatches"]), "despacho duplicado")
    previous = None
    joined = []
    observed = set()
    for claim in occupation["claims"]:
        key = claim["key"]
        start, end = claim["start"], claim["end"]
        require(key not in observed and type(start) is int and type(end) is int and 0 < start < end
                and (previous is None or previous["end"] <= start), "exclusividad")
        require(isclose((end-start)/1e9, seconds(claim["seconds"]), abs_tol=1e-6), "relojes")
        observed.add(key)
        if claim["component"] != "review":
            native = records.get(key)
            require(native and native["claimed"] is True and native["released"] is True
                    and native["stage"] == claim["component"] and native["round"] == claim["round"]
                    and isclose(seconds(native["held"]), claim["seconds"], abs_tol=1e-5), "StageLease")
            if (previous and previous["component"] == claim["component"] == "dq_pilot"
                    and previous["round"] == claim["round"]):
                first = records[previous["key"]]
                if (first["native_status"] == native["native_status"] == "SUCCEEDED"
                        and not previous["guard"] and not claim["guard"]
                        and native["inference_seconds"] is not None):
                    # Sobreestimación intencionada. Conserva la inferencia siguiente
                    # y asigna coste cero a todo lo demás entre ambas liberaciones.
                    span = (end - previous["end"])/1e9
                    generation = seconds(native["inference_seconds"])
                    require(0 < generation <= claim["seconds"], "generación")
                    joined.append(dict(first=previous["key"], second=key, turn=claim["round"] + 1,
                                       optimistic_seconds=span - generation))
        previous = claim
    require(all(x["claimed"] == x["released"] == (k in observed) for k, x in records.items()), "liberaciones")
    stages = run["stage_wall_seconds"]
    event_totals = Counter()
    for event in run["events"]:
        event_totals[event["stage"]] += seconds(event["elapsed_seconds"])
    require(event_totals.keys() == stages.keys()
            and all(isclose(event_totals[k], seconds(v), abs_tol=1e-6) for k, v in stages.items()),
            "etapas")
    dq = seconds(stages.get("question", 0))
    review = seconds(stages.get("awaiting_question_review", 0))
    benefit = sum(item["optimistic_seconds"] for item in joined)
    require(benefit <= dq and (not complete or dq + review <= total), "camino crítico")
    return dict(consecutive_successes=joined, optimistic_seconds=benefit,
                stage_seconds=stages, registration_to_top10_s=total,
                hypothetical_same_round_s=(total - benefit if complete else None),
                hypothetical_free_dq_and_review_s=(total - dq - review if complete else None),
                seconds_over_600=(total - 600 if complete else None))


def eligible_recovery(primary, recovery):
    require(primary["fixture"] == recovery["fixture"] and primary["id"] != recovery["id"]
            and primary["description_sha256"] == recovery["description_sha256"]
            and primary["status"] == "stopped" and primary["stop_code"] in {"INVALID_TEXT", "STOPPED_MEMORY"}
            and not primary["turns"] and not primary["questions"] and not primary["ct2l"]
            and primary["events"][-1]["round"] == 0 and primary["events"][-1]["stage"] == "text"
            and primary["events"][-1]["next"] == "stopped"
            and primary["marks"][0]["ms"] < recovery["marks"][0]["ms"], "recuperación del E0")


def observations(run, literals, audit):
    require(len(literals) == 3 and len(run["turns"]) == len(run["questions"]) <= 3
            and audit["status"] == run["status"], "rondas")
    marks = run["marks"]
    sequence = [("inicio", 0)]
    for i, turn in enumerate(run["turns"], 1):
        sequence.append(("pregunta_visible", i))
        if turn["answer"] is not None:
            sequence.append(("respuesta", i))
    require([(mark["marca"], mark["turno"]) for mark in marks] == sequence
            and all(a["ms"] <= b["ms"] for a, b in zip(marks, marks[1:])), "marcas de Chromium")
    rows = []
    for n, item in enumerate(literals, 1):
        chosen = [s for s in audit["steps"] if s["round"] == n and s["selected"]]
        require(item["round"] == n and len(item["attempts"]) <= 3, "posición")
        published = n <= len(run["turns"])
        origin = item["origin"]
        row = dict(turn=n, question=item["question"], answer=item["answer"], origin=origin,
                   cause=item["cause"], published=published, authored=False, wait_s=None)
        if not published:
            require(item["question"] is None and not chosen and origin is None, "ausencia de publicación")
        else:
            turn, latency = run["turns"][n-1], run["questions"][n-1]
            require(turn["question"] == item["question"] and turn["answer"] == item["answer"]
                    and latency["n"] == n, "publicación")
            visible, start = marks[2*n-1], marks[2*n-2]
            row["wait_s"] = seconds(latency["wait"])
            require(isclose((visible["ms"] - start["ms"])/1000, row["wait_s"], abs_tol=1e-6),
                    "espera de Chromium")
            row.update(entity=item["entity"], attribute=item["prop"])
            if origin == "deterministic_fallback":
                require(not chosen and item["cause"] in {"memory", "technical", "semantic"}, "respaldo")
            else:
                require(len(chosen) == 1 and origin in {"dq_selected", "dq_generated_guided", "dq_generated"},
                        "procedencia")
                proof = chosen[0]
                last = item["attempts"][-1]
                require(proof["release"] == last["key"] and proof["origin"] == last["origin"] == origin
                        and proof["level"] == last["level"] in {"A", "B"} and last["review"]["status"] == "ACCEPTED"
                        and proof["question"] == last["projected"] == item["question"], "dictamen")
                if origin != "dq_selected":
                    require(proof["proof"] is True and proof["supplied"] is False and proof["templates"] is False
                            and not proof["issue"] and last["literal"] == item["question"], "autoría")
                    row["authored"] = True
        rows.append(row)
    return rows


def check_reserve(run, ranking):
    require(ranking["id"] == run["id"] and ranking["reopened"] is True
            and ranking["status"] == run["status"] and ranking["stop"] == run["stop_code"]
            and ranking["round"] == len(run["turns"]), "expediente reabierto")
    retrieved = sorted(d["round"] for d in run["dispatches"]
                       if d["stage"] == "crosstext2loc" and d["native_status"] == "SUCCEEDED")
    reserves = ranking["reserves"]
    require(retrieved == list(range(len(reserves))) and all(len(r) == len(set(r)) == 50 for r in reserves),
            "reservas Top-50")
    if run["status"] == "completed":
        require(len(reserves) == 4 and [x["candidate_id"] for x in ranking["final"]["results"]]
                == reserves[-1][:10], "Top-10 final")
    else:
        require(not ranking["final"], "cierre parcial")
    return len(reserves)


def check_memory_fallback(run, item, proof, claims):
    """Este contraste solo acredita el respaldo personal de desarrollo."""
    choice = proof["choice"]
    turn = item["round"]
    require(proof["case"] == run["fixture"] and proof["turn"] == turn and item["cause"] == "memory"
            and proof["trigger"] == "STOPPED_MEMORY" and proof["answer"] == item["answer"]
            and choice["question"] == item["question"] and choice["referent"] == item["entity"]
            and choice["property"] == item["prop"] and choice["level"] in {"A", "B"}
            and choice["model_calls"] == 0 and not choice["reasons"]
            and choice["reviewer"] == "observable-templates/v1"
            and all(choice["checks"][k] is True for k in ("nonredundant", "grounded_options_or_neutral",
                                                          "same_visual_referent", "human_answerable")),
            "respaldo de desarrollo")
    require(len(item["attempts"]) == 1 and proof["ranked"] is True and proof["next_steps"]
            == [["text", "SUCCEEDED"], ["retrieval", "SUCCEEDED"]], "continuidad tras el veto")
    attempt = item["attempts"][0]
    offsets = [i for i, c in enumerate(claims) if c["key"] == attempt["key"]]
    require(len(offsets) == 1, "reserva del veto")
    offset, = offsets
    require(attempt["status"] == "STOPPED_MEMORY" and attempt["literal"] is None
            and not attempt["review"] and claims[offset]["guard"] and claims[offset]["generation_s"] is None
            and all(len(proof[k]) == 64 and all(ch in "0123456789abcdef" for ch in proof[k])
                    for k in ("release_sha256", "proof_sha256"))
            and [(c["component"], c["round"]) for c in claims[offset:offset+3]]
            == [("dq_pilot", turn-1), ("qwen", turn), ("crosstext2loc", turn)], "secuencia de respaldo")
    return dict(proof=proof["proof_sha256"], release=proof["release_sha256"], protected_review=False)


def crosscheck(run, occupation, literals, ranking, fallbacks):
    """Vincula también los intentos fallidos y las rondas sin publicación."""
    claims = occupation["claims"]
    native = {d["operation"]: d for d in run["dispatches"]}
    attempts = [(x["round"]-1, n, a) for x in literals for n, a in enumerate(x["attempts"], 1)]
    require([a["key"] for _, _, a in attempts] == [c["key"] for c in claims if c["component"] == "dq_pilot"],
            "orden de intentos DQ")
    events = [e for e in run["events"] if e["stage"] == "question"]
    require(len(events) == len(attempts), "eventos de pregunta")
    calls = []
    first, later = 0.0, 0.0
    for (index, n, a), event in zip(attempts, events, strict=True):
        require(index == event["round"], "ronda de pregunta")
        if n == 1:
            first += seconds(event["elapsed_seconds"])
        else:
            later += seconds(event["elapsed_seconds"])
        d = native[a["key"]]
        require(a["slot"] == n and d["round"] == index and d["native_status"] == a["status"]
                and d["claimed"] is d["released"] is True, "recibo de intento")
        if d["inference_seconds"] is not None:
            calls.append(seconds(d["inference_seconds"]))
    fallback_rows = [item for item in literals if item["origin"] == "deterministic_fallback"]
    require(len(fallback_rows) == len(fallbacks), "recibos de respaldo")
    matched = [check_memory_fallback(run, item, proof, claims)
               for item, proof in zip(fallback_rows, fallbacks, strict=True)]
    return dict(reserves=check_reserve(run, ranking), dq_dispatches=len(attempts), generations_s=calls,
                first_attempts_s=first, additional_attempts_s=later,
                hypothetical_no_additional_attempts_s=(run["registration_to_chromium_top10_seconds"] - later
                                                       if run["status"] == "completed" else None),
                fallbacks=matched, held_s=sum(c["seconds"] for c in claims),
                stability_s=sum(seconds(v) for v in run["stability_windows"]["wait_seconds"].values()))


def summary(rows):
    return dict(planned=len(rows), published=sum(r["published"] for r in rows),
                attributes=dict(Counter(r["attribute"] for r in rows if r["published"])),
                authored=sum(r["authored"] for r in rows),
                origins=dict(Counter(r["origin"] for r in rows if r["published"])))


def compare(primary, recovery=None):
    seen_ids, seen_keys, inputs = set(), set(), {}
    runs, all_rows = {}, {}
    for series, folder in (("primary", primary), ("recovery", recovery)):
        if folder is None:
            continue

        def read(name):
            raw = (folder / name).read_bytes()
            inputs[f"{series}/{name}"] = hashlib.sha256(raw).hexdigest()
            return json.loads(raw)

        times, claims, literals = read("tiempos.json"), read("ocupacion.json"), read("literales.json")
        rankings = read("rankings.json")
        has_fallback = any(x["origin"] == "deterministic_fallback" for v in literals.values() for x in v)
        proofs = read("respaldo.json") if has_fallback else []
        require(set(rankings) == set(literals) and all(p["case"] in rankings for p in proofs), "inventario de cierres")
        by_name = {r["case"]: r for r in claims}
        require(len(times) == len(claims) == len(by_name) == len(literals)
                and set(by_name) == set(literals) == {r["fixture"] for r in times}, "inventario")
        runs[series] = {}
        for run in times:
            name, sid = run["fixture"], run["id"]
            require(isinstance(name, str) and name.isalnum() and str(UUID(sid)) == sid and sid not in seen_ids, "UUID")
            seen_ids.add(sid)
            if series == "recovery":
                require(name in all_rows, "ficha original")
                eligible_recovery(all_rows[name], run)
            keys = {r["key"] for r in by_name[name]["claims"]} | {d["operation"] for d in run["dispatches"]}
            require(seen_keys.isdisjoint(keys), "operación repetida")
            seen_keys.update(keys)
            runs[series][name] = dict(id=sid, status=run["status"], stop=run["stop_code"],
                timing=intervals(run, by_name[name]),
                trace=crosscheck(run, by_name[name], literals[name], rankings[name],
                                 [p for p in proofs if p["case"] == name]),
                rounds=observations(run, literals[name], read(f"auditoria-{name}.json")))
            all_rows[name] = run
    baseline = [r for x in runs["primary"].values() for r in x["rounds"]]
    coverage = [r for case in {**runs["primary"], **runs.get("recovery", {})}.values() for r in case["rounds"]]
    return dict(inputs=inputs, runs=runs, primary=summary(baseline), coverage=summary(coverage),
                dispatch_allowed=False, model_calls=0, residency_enabled=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("primary", type=Path)
    parser.add_argument("--recovery", type=Path)
    opts = parser.parse_args()
    print(json.dumps(compare(opts.primary, opts.recovery), ensure_ascii=False, indent=2, allow_nan=False))
