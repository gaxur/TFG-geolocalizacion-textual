"""Contraste de efectos ordinarios antes de su revisión para Atlas.

Solo admite el caso de respaldo por un veto de memoria ya liberado y
proyecciones desde un cálculo físico. No publica terminales ni permisos.
"""
from hashlib import sha256
import json
from types import SimpleNamespace

from scripts.personal_ct2l_exact_rounds import same_clip_prefix
from scripts.personal_dq_fallback import verified_question_prefix
from src.tfg_phase0.dialogue_text_blocks import digest, literal_turn, text_digest
from src.tfg_phase0.pgx_supervisor_dispatch import valid_sha


def require(test, name):
    if not test:
        raise ValueError(f"Vínculo de desarrollo inválido en {name}")


def worker(state, stage, index, status="SUCCEEDED"):
    row, = (r for r in state["workers"] if r["operation"]["stage"] == stage
            and r["operation"]["round"] == index)
    op, terminal = row["operation"], row["terminal"]
    require(op["session_id"] == state["id"] and op["source"] == "supervised"
            and row["status"] == terminal["status"] == status and terminal["released"] is True
            and all(terminal[k] == v for k, v in op.items()), "operación")
    return row


def release_of(native, raw, expected, component):
    require(sha256(raw).hexdigest() == expected, "huella de liberación")
    release = json.loads(raw)
    lease = release["lease"]
    require(release["terminal_sha256"] == digest(native) and release["cgroup_state"] == "removed"
            and lease["component"] == component and lease["operation_id"] == native["operation_id"]
            and lease["operation_sha256"] == native["operation_sha256"]
            and native["ground_truth_used"] is False, "liberación")
    return release


def check_saved_prefix(state, index):
    """Coteja la sesión persistida con las admisiones y las filas nativas hasta Eᵢ."""
    require(type(index) is int and 0 <= index <= 3 and len(state["turns"]) >= index, "ronda")
    text = state["text_state"]
    for i in range(index + 1):
        source, turns = state["description"], []
        if i:
            turn = state["turns"][i - 1]
            source = turn["answer"]
            require(turn["round"] == i and isinstance(source, str) and source.strip(), "respuesta")
            turns = [literal_turn(turn["question"], source)]
        event = text["events"][i]
        proposal, review = event["proposal"], event["review"]
        admission = state["text_admissions"][str(i)]
        require(admission["turn"] == i and admission["source"] == source and proposal["turns"] == turns
                and proposal["context_sha256"] == digest(dict(text, events=text["events"][:i]))
                and review["proposal_sha256"] == digest(proposal) and review["decision"] == "admitted"
                and review["verdict"] == admission["final_verdict"]
                and state["text_proposals"][i] == dict(proposal=proposal, review=review), "turno admitido")
        query = state["queries"][i]
        saved = state["rankings"][i]
        rank = saved["ranking"]
        native = rank["native_ranking"]
        require(saved["round"] == i and saved["query"] == query
                and query["state_sha256"] == digest(dict(text, events=text["events"][:i+1]))
                and native["text_sha256"] == query["text_sha256"] == text_digest(query["text"])
                and native["query"] == {"text": query["text"]} and native["ground_truth_used"] is False
                and native["catalog_identity"] == saved["catalog_identity"]
                and rank["gallery_id"] == saved["catalog_identity"]["gallery_id"], "consulta guardada")
        rows = native["ranking"]
        results = rank["results"]
        require(len(results) == len(rows) == rank["candidate_count"] == saved["catalog_identity"]["candidate_count"] == 1671
                and len({row["candidate_id"] for row in rows}) == 1671 and rank["exhaustive"] is True
                and saved["reserve"] == results[:50]
                and native["reserve_top50"] == [r["candidate_id"] for r in results[:50]]
                and all(row["rank"] == n and result == dict(candidate_id=row["candidate_id"], rank=n,
                        lat=row["latitude"], lon=row["longitude"], score=row["cosine_similarity"])
                        for n, (row, result) in enumerate(zip(rows, results, strict=True), 1)),
                "reserva y resultados guardados")
        retrieval = worker(state, "retrieval", i)["terminal"]
        telemetry = retrieval["telemetry"]
        physical, projected = telemetry.get("supervisor_terminal"), telemetry.get("ct2l_projection")
        require((physical is None) != (projected is None), "procedencia de CT2L")
        source = physical if physical is not None else projected
        require(retrieval["result"] == rank and source["ground_truth_used"] is False
                and source["ranking_sha256"] == digest(dict(rows=rows, reserve=rows[:50], top_k=rows[:10],
                                                       text_sha256=query["text_sha256"])), "ranking del terminal")


def projection(state, index, raw_release):
    """La abstención enlaza la admisión actual con el ranking físico completo."""
    check_saved_prefix(state, index)
    dest = worker(state, "retrieval", index)
    tele = dest["terminal"]["telemetry"]
    proof = tele["ct2l_projection"]
    require(not tele.get("supervisor_terminal") and proof["ground_truth_used"] is False
            and proof["contract"] == "development-ct2l-cpu-exact-projection/v1"
            and digest({k: v for k, v in proof.items() if k != "sha256"}) == proof["sha256"]
            and all(type(proof[k]) is int and proof[k] == 0 for k in ("new_native_launches", "new_model_forwards")),
            "proyección")
    original, target = proof["origin"], proof["destination"]
    i = original["operation"]["round"]
    prefix = dict(state, round=index, queries=state["queries"][:index+1], rankings=state["rankings"][:index+1],
                  text_state=dict(state["text_state"], events=state["text_state"]["events"][:index+1]))
    require(same_clip_prefix(prefix, i, index), "prefijo CLIP")
    origin = worker(state, "retrieval", i)
    source = origin["terminal"]["telemetry"]
    native = source["supervisor_terminal"]
    release = release_of(native, raw_release, original["release_sha256"], "crosstext2loc")
    qwen = worker(state, "text", index)["terminal"]["telemetry"]["supervisor_terminal"]
    require(qwen["status"] == "SUCCEEDED" and qwen["ground_truth_used"] is False
            and target["admission"] == dict(description_sha256=text_digest(state["description"]),
                interpretation_sha256=digest(state["text_proposals"][index]), qwen_terminal_sha256=digest(qwen),
                text_admission_sha256=digest(state["text_admissions"][str(index)])), "admisión de destino")
    require(original["operation"] == origin["operation"] and target["operation"] == dest["operation"]
            and original["expected_sha256"] == native["operation_sha256"] != target["expected_sha256"]
            and valid_sha(target["expected_sha256"]) and not source.get("ct2l_projection")
            and original["terminal_sha256"] == digest(native) and release["lease"]["session_id"] == state["id"]
            and native["release_verified"] is True and native["status"] == "SUCCEEDED"
            and native["postflight_sha256"] == release["postflight_sha256"]
            and proof["runtime_profile"] == native["runtime_profile"]
            and proof["live_assets_sha256"] == source["ct2l_asset_continuity"]["assets_sha256"], "origen")
    rank = state["rankings"][index]["ranking"]
    rows = rank["native_ranking"]["ranking"]
    raw = dict(rows=rows, reserve=rows[:50], top_k=rows[:10], text_sha256=state["queries"][index]["text_sha256"])
    require(digest(raw) == native["ranking_sha256"] == proof["ranking_sha256"], "orden y puntuaciones")
    return dict(kind="ct2l_projection", origin=i, destination=index, proof=proof["sha256"],
                terminal=original["terminal_sha256"], release=original["release_sha256"],
                ranking=digest(raw), new_forwards=0, protected_accepted=False, dispatch_allowed=False)


def fallback(state, index, raw_release, *, decision_sha256, retrieval_sha256):
    """Un respaldo es un efecto propio, separado del terminal negativo de DQ."""
    check_saved_prefix(state, index)
    event = state["development_fallbacks"][str(index)]
    require(digest(event) == decision_sha256 and type(index) is int and 0 <= index < 3, "decisión")
    veto = worker(state, "question", index, "STOPPED_MEMORY")
    term = veto["terminal"]
    native = term["telemetry"]["supervisor_terminal"]
    attempt, = event["released_attempts"]
    released = release_of(native, raw_release, attempt["release"]["sha256"], "dq_pilot")
    require(term["result"] == {} and not veto.get("question_review") and not veto.get("question_admission")
            and native["status"] == event["trigger"] == attempt["status"] == "STOPPED_MEMORY"
            and native["operation_id"] == event["operation_id"] == term["operation_id"]
            and native["component"] == "dq_pilot" and native["stage"] == f"E{index}" and native["result"] is None
            and attempt["device"] == "gb10_ats_sequential" and native["release"]["cuda_released"] is True
            and released["execution_id"] == native["process"]["execution_id"]
            and released["postflight_sha256"] == attempt["reconciliation"]["final_postflight_sha256"]
            and native["evidence"]["postflight_sha256"] == attempt["reconciliation"]["postflight_sha256"],
            "veto de DQ")
    prefix = dict(state, round=index, turns=state["turns"][:index], queries=state["queries"][:index+1],
                  rankings=state["rankings"][:index+1], panels=state["panels"][:index+1],
                  text_state=dict(state["text_state"], events=state["text_state"]["events"][:index+1]))
    ct = worker(state, "retrieval", index)["terminal"]["telemetry"]
    key = ct["ct2l_projection"]["sha256"] if "ct2l_projection" in ct else digest(ct["supervisor_terminal"])
    payload = dict(panel=worker(state, "panel", index)["terminal"]["result"], original=state["description"],
                   history=prefix["turns"], ranking=prefix["rankings"][-1]["ranking"],
                   accumulated_description=prefix["queries"][-1]["text"], ct2l_terminal_sha256=key)
    require(key == retrieval_sha256 and digest(payload) == event["input_sha256"]
            and verified_question_prefix(SimpleNamespace(question_retrieval_hash=lambda _: retrieval_sha256),
                                         prefix, payload, digest), "prefijo del respaldo")
    turn = state["turns"][index]
    observation = event["observation_check"]
    require(event["origin"] == "deterministic_fallback" and event["level"] == "B" and event["reasons"] == []
            and event["reviewer"] == "observable-templates/v1" and event["ground_truth_used"] is False
            and event["model_calls"] == 0 and type(event["model_calls"]) is int
            and event["round"] == turn["round"] == index+1 and event["question"] == turn["question"]
            and not turn["clarifications"] and event["question"] not in [r["question"] for r in prefix["turns"]]
            and event["referent"] == observation["entity"] and event["property"] == observation["property"]
            and event["checks"] == dict(nonredundant=True, grounded_options_or_neutral=True,
                  same_visual_referent=True, human_answerable=True, discriminative=False), "plantilla B")
    return dict(kind="deterministic_fallback", round=index+1, decision=decision_sha256,
                veto=digest(native), retrieval=key, generated=False, new_forwards=0,
                protected_accepted=False, dispatch_allowed=False)


def project_cpu(state, index, profile, ranking):
    """Prueba el proyector PGX existente con la salida completa del cálculo de origen."""
    from backend.atlas_api.dialogue_pgx_projection import ReleasedProjection

    check_saved_prefix(state, index)
    row = worker(state, "retrieval", index)
    meta = row["terminal"]["telemetry"]
    source = meta.get("ct2l_projection") or meta["supervisor_terminal"]
    runtime = source["runtime_profile"]
    require(digest(ranking) == source["ranking_sha256"] and source["ground_truth_used"] is False
            and runtime["candidate_count"] == 1671 and runtime["reserve"] == 50 and runtime["k_output"] == 10,
            "perfil nativo")
    payload = dict(query=state["queries"][index], catalog_identity=state["rankings"][index]["catalog_identity"])
    receipt = dict(ranking=ranking, runtime_profile={k: runtime[k] for k in ("device", "dtype", "threads")})
    result = ReleasedProjection(profile, require_cpu=True)(row["operation"], payload, receipt)
    require(result.pop("runtime_profile") == receipt["runtime_profile"]
            and result == row["terminal"]["result"] == state["rankings"][index]["ranking"], "salida PGX")
    return digest(result)
