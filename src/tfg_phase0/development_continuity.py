"""Diagnóstico de B-11 sobre una simulación factorial exterior con prefijos.

No lee el GT ni realiza inferencias. No certifica observación, procedencia de
la evidencia, tiempos, liberaciones físicas, permisos ni aptitud científica.
La salida no contiene frases, posiciones, candidatos ni recibos privados.
"""
from hashlib import sha256
from math import isfinite

from .development_dialogue_profile import verify_session
from .development_trajectory_receipts import account, require
from .dialogue_text_blocks import digest
from .factorial_observer_receipts import verify_persisted


def _ids(rows):
    return [row["candidate_id"] for row in rows]


def _ranks(rows):
    return all(type(row["rank"]) is int and row["rank"] == i for i, row in enumerate(rows, 1))


def _projection(transfer, entry):
    rows = entry["ranking"]["results"]
    require(transfer["ground_truth_used"] is False
            and transfer["catalog_identity"] == entry["catalog_identity"]
            and transfer["query"] == entry["query"]
            and transfer["reserve_top50"] == _ids(rows[:50])
            and len(transfer["results"]) == len(rows), "traspaso del ranking")
    for projected, original in zip(transfer["results"], rows, strict=True):
        require(all(projected[new] == original[old] for new, old in (
            ("candidate_id", "candidate_id"), ("rank", "rank"), ("latitude", "lat"),
            ("longitude", "lon"), ("cosine_similarity", "score"))), "correspondencia del traspaso")


def _retrieval(state, workers, turn, gallery):
    admission = state["text_admissions"][str(turn)]
    query = state["queries"][turn]
    entry = state["rankings"][turn]
    source = state["turns"][turn - 1]["answer"] if turn else state["description"]
    require(admission["source"] == source and admission["turn"] == turn
            and admission["raw_output"] == workers["text", turn]["result"]["raw_output"]
            and query["text_sha256"] == sha256(query["text"].encode()).hexdigest()
            and query["query_id"] == state["id"] and query["round"] == entry["round"] == turn
            and query["status"] == "READY_FOR_CT2L" and query["context_positions"] == 300
            and 2 <= query["accumulated"]["positions"] <= 300
            and entry["query"] == query, "fuente y consulta acumulada")
    ranking = entry["ranking"]
    rows = ranking["results"]
    ids = set(_ids(rows))
    require(ranking == workers["retrieval", turn]["result"] and ranking["exhaustive"] is True
            and len(ids) == len(rows) == ranking["candidate_count"] >= 50
            and _ranks(rows) and all(isfinite(row["score"]) for row in rows)
            and entry["reserve"] == rows[:50]
            and (gallery is None or gallery == ids), "ranking y reserva")
    return ids


def _exchange(state, workers, index, observer, receipt, location, variant):
    turn = state["turns"][index]
    panel = workers["panel", index]["result"]
    ranking = state["rankings"][index]["ranking"]
    question = workers["question", index]
    result = question["result"]
    candidates = panel["candidates"]
    images = panel["images"]
    ranks = [image["rank"] for image in images]
    require(state["panels"][index] == dict(panel, round=index, ranking_sha256=digest(ranking))
            and _ids(candidates) == _ids(ranking["results"][:10]) and _ranks(candidates)
            and panel["image_count"] == len(ranks) == len(set(ranks))
            and all(type(rank) is int and 1 <= rank <= len(candidates)
                    and candidates[rank - 1]["candidate_id"] == image["candidate_id"]
                    for rank, image in zip(ranks, images, strict=True))
            and result["panel_sha256"] == digest(panel)
            and result["validated"] is True and result["main_question"] == turn["question"]
            and result["clarifications"] == turn["clarifications"], "panel y pregunta")
    request = dict(query_id=location, description=state["description"],
                   prior_turns=state["turns"][:index],
                   question={key:turn[key] for key in ("round", "question", "clarifications")})
    telemetry = question["telemetry"]
    envelope = dict(session_id=state["id"], request=request,
                    authorization_sha256=telemetry["pgx_authority_sha256"],
                    question_terminal_sha256=telemetry["supervisor_terminal"]["terminal_sha256"])
    return verify_persisted(receipt, envelope, observer, origin_variant=variant, answer=turn["answer"])


def _branch(base, branch, *, osm, vlm):
    require(branch["status"] == "completed" and branch["source"] == "simulation"
            and branch["interactive_modules"] == {"dialogue":True, "osm":osm, "vlm":vlm}
            and branch["id"] != base["id"] and branch["dialogue_profile_sha256"] == base["dialogue_profile_sha256"],
            "identidad de la variante")
    prefix = branch["prefix_reuse"]
    require(prefix["base_session_id"] == base["id"] and prefix["origins"][base["id"]] == digest(base)
            and prefix["handoff_sha256"] == digest(base["refinement_handoff"])
            and all(branch[key] == base[key] for key in ("turns", "rankings", "queries", "text_admissions",
                    "panels", "refinement_handoff", "description")), "procedencia del prefijo")
    extra = [row for row in branch["workers"] if row["operation"]["stage"] in ("osm", "vlm")]
    expected = [name for name, enabled in (("osm", osm), ("vlm", vlm)) if enabled]
    require([row["operation"]["stage"] for row in extra] == expected, "factores independientes")
    reserve = _ids(base["rankings"][-1]["reserve"])
    for row in extra:
        terminal = row["terminal"]
        order = terminal["result"]["candidate_order"]
        require(terminal["released"] is True and terminal["status"] == row["status"] == "SUCCEEDED"
                and all(terminal[k] == v for k, v in row["operation"].items())
                and len(order) == 50 and set(order) == set(reserve), "reserva de refinamiento")
    final = branch["final_ranking"]["results"]
    require(_ranks(final) and _ids(final) == order[:10] and len(final) == 10, "Top-10 refinado")
    return extra


def audit_dialogue_branches(states, *, receipts, observer, location, variant, profile_sha256):
    """Coteja V05 y las tres ramas de refinamiento, después de reabrir el adaptador."""
    base, osm, vlm, both = states
    require(base["source"] == "simulation" and len({s["id"] for s in states}) == 4
            and base["interactive_modules"] == {"dialogue":True, "osm":False, "vlm":False}
            and len(receipts) == len(base["panels"]) == 3, "alcance de simulación")
    for state in states:
        verify_session(state, seal=profile_sha256)
    trajectory = account(base)
    workers = {(row["operation"]["stage"], row["operation"]["round"]):row["terminal"]
               for row in base["workers"]}
    require(len(workers) == len(base["workers"]) == 14, "operaciones de la base")
    gallery = None
    observed = set()
    units = []
    for i in range(4):
        gallery = _retrieval(base, workers, i, gallery)
        units.extend(base["text_admissions"][str(i)]["admitted_units"])
        require(" ".join(units) == base["queries"][i]["text"], "conservación de unidades")
        if i < 3:
            observed.add(_exchange(base, workers, i, observer, receipts[i], location, variant))
    require(len(observed) == 3 and len({r["result"]["receipt_sha256"] for r in receipts}) == 3,
            "observaciones distintas")
    handoff = base["refinement_handoff"]
    proof = handoff["provenance"]
    r = handoff["refinement_result"]
    reserve = _ids(base["rankings"][-1]["reserve"])
    require(proof["ground_truth_used"] is False and proof["session_id"] == base["id"]
            and proof["reserve_size"] == 50 and proof["catalog_size"] == len(gallery)
            and r["original_description"] == base["description"] and r["final_stage"] == "E3"
            and r["cartographic_description"] == base["queries"][-1]["text"]
            and r["human_questions"] == [t["question"] for t in base["turns"]]
            and r["human_answers"] == [t["answer"] for t in base["turns"]]
            and r["reserve_top_n"] == reserve and _ids(base["final_ranking"]["results"]) == reserve[:10],
            "traspaso de E3")
    _projection(r["original_ct2l_ranking"], base["rankings"][0])
    _projection(r["last_valid_ranking"], base["rankings"][-1])
    first, = _branch(base, osm, osm=True, vlm=False)
    direct, = _branch(base, vlm, osm=False, vlm=True)
    shared, second = _branch(base, both, osm=True, vlm=True)
    require(first == shared and both["prefix_reuse"]["origins"][osm["id"]] == digest(osm)
            and first["operation"]["session_id"] == osm["id"]
            and direct["operation"]["session_id"] == vlm["id"]
            and second["operation"]["session_id"] == both["id"], "procedencia OSM y VLM")
    return dict(simulation_only=True, slots=trajectory["slots"], profiles=1, trajectories=1,
                observed=len(observed), stages=4, arms=4, gallery_size=len(gallery),
                osm_calls=1, vlm_calls=2, protected_runs=0, issued_authorizations=0,
                certifies_custody=False, certifies_b11=False, dispatch_allowed=False)
