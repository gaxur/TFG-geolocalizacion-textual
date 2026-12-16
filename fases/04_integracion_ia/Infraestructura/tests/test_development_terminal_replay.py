"""Coherencia del prefijo de desarrollo. Todos los datos son sintéticos."""
from copy import deepcopy

import pytest

from scripts.development_terminal_replay import check_saved_prefix
from src.tfg_phase0.dialogue_text_blocks import digest, literal_turn, text_digest


@pytest.fixture
def snapshot():
    rows = [dict(rank=i, latitude=0, longitude=0, cosine_similarity=0, candidate_id=str(i))
            for i in range(1, 1672)]
    results = [dict(rank=i, lat=0, lon=0, score=0, candidate_id=str(i)) for i in range(1, 1672)]
    catalog = dict(gallery_id="test", candidate_count=len(rows))
    text = "a street"
    stamp = text_digest(text)
    seal = digest(dict(rows=rows, reserve=rows[:50], top_k=rows[:10], text_sha256=stamp))
    turn = dict(round=1, question="¿De qué color es?", answer="No lo distingo.")
    state = dict(id="test", description="Una calle.", turns=[turn], text_state=dict(events=[]),
                 text_proposals=[], text_admissions={}, queries=[], rankings=[], workers=[])
    for i in range(2):
        proposal = dict(context_sha256=digest(state["text_state"]),
                        turns=[literal_turn(turn["question"], turn["answer"])] if i else [])
        review = dict(decision="admitted", proposal_sha256=digest(proposal), verdict={})
        event = dict(proposal=proposal, review=review)
        state["text_proposals"].append(deepcopy(event))
        state["text_state"]["events"].append(event)
        state["text_admissions"][str(i)] = dict(turn=i, final_verdict={},
                                               source=turn["answer"] if i else state["description"])
        query = dict(text=text, text_sha256=stamp, state_sha256=digest(state["text_state"]))
        state["queries"].append(query)
        native = dict(ranking=deepcopy(rows), query=dict(text=text), text_sha256=stamp,
                      ground_truth_used=False, catalog_identity=catalog, reserve_top50=[r["candidate_id"] for r in rows[:50]])
        ranking = dict(exhaustive=True, candidate_count=len(rows), gallery_id="test",
                       results=deepcopy(results), native_ranking=native)
        state["rankings"].append(dict(round=i, query=query, catalog_identity=catalog, ranking=ranking,
                                      reserve=deepcopy(results[:50])))
        op = dict(session_id="test", stage="retrieval", round=i, source="supervised")
        key = "ct2l_projection" if i else "supervisor_terminal"
        terminal = dict(**op, status="SUCCEEDED", released=True, result=deepcopy(ranking),
                        telemetry={key: dict(ground_truth_used=False, ranking_sha256=seal)})
        state["workers"].append(dict(operation=op, terminal=terminal, status="SUCCEEDED"))
    return state


def test_replay_reads_only_the_requested_prefix(snapshot):
    check_saved_prefix(snapshot, 1)
    snapshot["turns"][0]["answer"] = "Una respuesta distinta."
    check_saved_prefix(snapshot, 0)
    with pytest.raises(ValueError, match="turno admitido"):
        check_saved_prefix(snapshot, 1)


@pytest.mark.parametrize("change", ["question", "both_reserves", "outside_top50", "catalog", "receipt", "double"])
def test_replay_rejects_divergence(snapshot, change):
    telemetry = snapshot["workers"][1]["terminal"]["telemetry"]
    if change == "question":
        snapshot["turns"][0]["question"] = "¿Cuántas hay?"
    elif change == "both_reserves":
        for item in snapshot["rankings"]:
            item["reserve"].reverse()
    elif change == "outside_top50":
        for item in snapshot["rankings"]:
            item["ranking"]["results"][1000]["score"] = -0.5
    elif change == "catalog":
        snapshot["rankings"][0]["catalog_identity"] = dict(gallery_id="other", candidate_count=1671)
    elif change == "receipt":
        telemetry["ct2l_projection"]["ranking_sha256"] = "0"*64
    elif change == "double":
        telemetry["supervisor_terminal"] = telemetry["ct2l_projection"]
    with pytest.raises(ValueError):
        check_saved_prefix(snapshot, 1)
