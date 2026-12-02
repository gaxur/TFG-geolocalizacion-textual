from copy import deepcopy
from hashlib import sha256
import json

import pytest

from backend.atlas_api.dialogue_handoff import project_independent_e0, project_refinement
from src.tfg_phase0 import dialogue_text_blocks as blocks


@pytest.fixture
def closure():
    sid = "test"
    state = blocks.begin_cartographic(sid, "Veo una plaza.")
    rows = [{"candidate_id": str(i), "rank": i, "score": 1 / i, "lat": 40.0, "lon": -3.0} for i in range(1, 254)]
    ranking = {"gallery_id": "madrid-50m", "results": rows, "native_ranking": {
        "gallery_id": "madrid-50m", "embedding_dataset_id": "embedding", "visual_dataset_id": "visual",
        "results": [{"candidate_id": x["candidate_id"], "rank": x["rank"], "cosine_similarity": x["score"],
                     "latitude": x["lat"], "longitude": x["lon"]} for x in rows],
    }}
    session = {"id": sid, "status": "completed", "stop_code": "NO_USEFUL_QUESTION", "turns": [],
               "description": "Veo una plaza.", "text_state": state, "events": [],
               "rankings": [{"round": 0, "ranking": ranking, "reserve": rows[:50], "query": {
                   "text": "I see a plaza.", "query_id": sid, "round": 0, "state_sha256": blocks.digest(state),
               }}]}
    docs = {"catalog": {"manifest_id": "catalog", "candidates": [{"candidate_id": x["candidate_id"],
             "latitude": x["lat"], "longitude": x["lon"]} for x in rows]},
             "embedding": {"embedding_dataset_id": "embedding"}, "visual": {"visual_dataset_id": "visual"}}
    blobs = {key: json.dumps(doc).encode() for key, doc in docs.items()}
    return session, {key: sha256(blob).hexdigest() for key, blob in blobs.items()}, {
        f"{key}_bytes": blob for key, blob in blobs.items()
    }


def test_project_refinement_preserves_full_ranking_and_reserve(closure):
    session, hashes, blobs = closure
    handoff = project_refinement(session, hashes, **blobs)
    result = handoff["refinement_result"]
    assert result["contract_version"] == "refinement_result/v1" and result["final_stage"] == "E0"
    assert result["reserve_top_n"] == tuple(str(i) for i in range(1, 51))
    assert len(result["last_valid_ranking"]["results"]) == 253
    assert result["last_valid_ranking"]["results"][52]["cosine_similarity"] == 1 / 53
    assert handoff["provenance"]["stop_code"] == "NO_USEFUL_QUESTION"


@pytest.mark.parametrize("field", ["reserve", "score", "catalog_sha256", "state", "status"])
def test_project_refinement_rejects_unbound_inputs(closure, field):
    session, hashes, blobs = closure
    final = session["rankings"][-1]
    if field == "reserve":
        final["reserve"] = list(reversed(final["reserve"]))
    elif field == "score":
        final["ranking"]["results"][0]["score"] = .9
    elif field == "catalog_sha256":
        hashes["catalog"] = "0" * 64
    elif field == "state":
        final["query"]["state_sha256"] = "0" * 64
    else:
        session["status"] = "stopped"
    with pytest.raises(ValueError):
        project_refinement(session, hashes, **blobs)


def test_project_refinement_rebuilds_top_50_with_larger_catalogue(closure):
    session, hashes, blobs = closure
    initial = session["rankings"][0]
    initial["ranking"]["gallery_id"] = initial["ranking"]["native_ranking"]["gallery_id"] = "expanded"
    projected_rows = initial["ranking"]["results"]
    native_rows = initial["ranking"]["native_ranking"]["results"]
    catalog = json.loads(blobs["catalog_bytes"])
    new_row = {"candidate_id": "254", "rank": 254, "score": 1 / 254, "lat": 40.0, "lon": -3.0}
    new_native = {"candidate_id": "254", "rank": 254, "cosine_similarity": 1 / 254,
                  "latitude": 40.0, "longitude": -3.0}
    projected_rows.append(new_row)
    native_rows.append(new_native)
    catalog["candidates"].append({"candidate_id": "254", "latitude": 40.0, "longitude": -3.0})
    blobs["catalog_bytes"] = json.dumps(catalog).encode()
    hashes["catalog"] = sha256(blobs["catalog_bytes"]).hexdigest()
    later = deepcopy(initial)
    later["round"] = later["query"]["round"] = 1
    for name, rows in (("score", later["ranking"]["results"]),
                       ("cosine_similarity", later["ranking"]["native_ranking"]["results"])):
        rows.insert(0, rows.pop())
        rows[0][name] = 1.0
        for i, row in enumerate(rows, 1):
            row["rank"] = i
    later["reserve"] = later["ranking"]["results"][:50]
    session["rankings"].append(later)
    session["turns"].append({"round": 1, "question": "¿Ves una fuente?", "clarifications": [],
                             "answer": "Sí, en el centro."})
    handoff = project_refinement(session, hashes, **blobs)
    result = handoff["refinement_result"]
    assert handoff["provenance"]["catalog_size"] == 254
    assert handoff["provenance"]["reserve_size"] == 50
    assert handoff["provenance"]["gallery_id"] == "expanded"
    assert len(result["last_valid_ranking"]["results"]) == 254
    assert result["original_ct2l_ranking"]["results"][-1]["candidate_id"] == "254"
    assert result["reserve_top_n"] == ("254", *(str(i) for i in range(1, 50)))


def test_project_independent_e0_preserves_stopped_source(closure):
    session, hashes, blobs = closure
    session.update(status="stopped", stop_code="STOPPED_MEMORY", round=0)
    checkpoint = session["rankings"][0]
    query = checkpoint["query"]
    query.update(status="READY_FOR_CT2L", text_sha256=blocks.text_digest(query["text"]))
    checkpoint["ranking"].update(exhaustive=True, candidate_count=253)
    original = deepcopy(session)

    result = project_independent_e0(session, hashes, validation_id="e0-replay", **blobs)

    assert session == original
    assert result["provenance"]["source_session_id"] == session["id"]
    assert result["provenance"]["session_id"] == "e0-replay"
    assert result["provenance"]["dialogue_enabled"] is False
    assert result["provenance"]["stop_code"] is None
    assert result["refinement_result"]["human_answers"] == ()
    assert len(result["refinement_result"]["reserve_top_n"]) == 50

    query["text_sha256"] = "invalid"
    with pytest.raises(ValueError, match="admitidos"):
        project_independent_e0(session, hashes, validation_id="e0-replay", **blobs)
