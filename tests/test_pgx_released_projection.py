from copy import deepcopy
from types import SimpleNamespace

import pytest

from backend.atlas_api.dialogue_pgx_projection import ReleasedProjection
from backend.atlas_api.dialogue_workers import StageStopped
from src.tfg_phase0 import dialogue_text_blocks as blocks


@pytest.fixture
def projection():
    ids = tuple(f"cell-{index:02}" for index in range(52))
    identity = {"gallery_id": "fixture", "candidate_count": len(ids)}
    return ReleasedProjection(SimpleNamespace(ids=ids, area={"catalog_identity": identity}, seal="a" * 64))


def test_qwen_projection_validates_format_and_original_text(projection):
    request = blocks.cartographic_request(blocks.begin_cartographic("fixture", "Veo una puerta."), [], arm="common")
    text = '[{"turn":0,"units":[{"text":"I see a door.","replaces":[]}]}]'
    result = {"text": text, "text_sha256": blocks.text_digest(text), "prompt_version": request["prompt_version"],
              "raw_output": " " + text, "producer": "Qwen/Qwen3-8B"}
    operation = {"stage": "text"}
    assert projection(operation, {"request": request}, result) == {
        "raw_output": result["raw_output"], "producer": "Qwen/Qwen3-8B"}
    with pytest.raises(StageStopped, match="Salida Qwen"):
        projection(operation, {"request": request}, {**result, "raw_output": "Different output"})


def test_ct2l_projection_preserves_the_full_ranking_and_handoff_identity(projection):
    rows = [{"candidate_id": cid, "rank": index, "cosine_similarity": 1 - index / 100,
             "latitude": 40.4 + index / 10000, "longitude": -3.7}
            for index, cid in enumerate(sorted(projection.candidate_ids), 1)]
    query = "I see a door."
    receipt = {"ranking": {"text_sha256": blocks.text_digest(query), "rows": rows,
                            "reserve": rows[:50], "top_k": rows[:10]}}
    operation = {"stage": "retrieval"}
    payload = {"query": {"text": query}, "catalog_identity": projection.identity}
    result = projection(operation, payload, receipt)
    assert result["native_ranking"]["ranking"] == rows
    assert result["native_ranking"]["profile_sha256"] == projection.profile_sha256
    assert result["native_ranking"]["reserve_top50"] == [row["candidate_id"] for row in rows[:50]]
    assert result["results"][0] == {"candidate_id": "cell-00", "rank": 1, "lat": 40.4001,
                                    "lon": -3.7, "score": 0.99}
    changed = deepcopy(receipt)
    changed["ranking"]["reserve"] = rows[1:51]
    with pytest.raises(StageStopped, match="Ranking fuera"):
        projection(operation, payload, changed)
    with pytest.raises(StageStopped, match="Ranking fuera"):
        projection(operation, {**payload, "query": {"text": "A different input"}}, receipt)


def test_dq_projection_preserves_the_question_and_binds_the_panel(projection):
    operation = {"stage": "question"}
    payload = {"panel": {"id": "fixture"}}
    result = {"question": "¿Cómo es la entrada?", "clarifications": ["¿De qué color es?"], "request_sha256": "b" * 64}
    assert projection(operation, payload, result) == {
        "main_question": result["question"], "clarifications": result["clarifications"],
        "validated": True, "panel_sha256": blocks.digest(payload["panel"])}
    with pytest.raises(StageStopped, match="Pregunta DQ-Pilot"):
        projection(operation, payload, {**result, "clarifications": [result["question"]]})
