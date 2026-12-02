from itertools import product
from collections import Counter

import pytest

from src.tfg_phase0.refinement_pipeline import OptionalStage, RefinementModules, plan_factorial_runs, run_refinements


def test_factorial_plan_binds_each_location_to_the_eight_variants():
    lengths = ("short",) * 8 + ("medium",) * 9 + ("long",) * 8
    locations = [
        {"location_id": f"{region}-{i}", "region": region, "description_length": length}
        for region in ("centro", "retiro") for i, length in enumerate(lengths)
    ]
    rows = plan_factorial_runs(locations)
    assert len(rows) == 400 and len({(row["location_id"], row["variant"]) for row in rows}) == 400
    assert Counter(row["variant"] for row in rows) == dict.fromkeys({row["variant"] for row in rows}, 50)
    assert sum(row["modules"].vlm for row in rows) == 200
    assert {row["modules"] for row in rows} == {RefinementModules(*flags) for flags in product((False, True), repeat=3)}
    assert rows == plan_factorial_runs(locations[::-1])
    with pytest.raises(ValueError, match="longitudes"):
        plan_factorial_runs([{**locations[0], "description_length": "long"}, *locations[1:]])
    crossed = [row.copy() for row in locations]
    crossed[0]["region"], crossed[-1]["region"] = crossed[-1]["region"], crossed[0]["region"]
    with pytest.raises(ValueError, match="por región"):
        plan_factorial_runs(crossed)
    with pytest.raises(ValueError, match="distintos"):
        plan_factorial_runs([locations[1], *locations[1:]])


@pytest.mark.parametrize("dialogue,osm,vlm", tuple(product((False, True), repeat=3)))
def test_optional_module_interfaces_preserve_all_candidates(dialogue, osm, vlm):
    ids = tuple(f"c{i}" for i in range(50))
    rows = [{"candidate_id": candidate_id, "cosine_similarity": 1 / (rank + 1)}
            for rank, candidate_id in enumerate(ids)]
    handoff = {"provenance": {"dialogue_enabled": dialogue}, "refinement_result": {
        "contract_version": "refinement_result/v1", "cartographic_description": "A square.",
        "original_description": "Una plaza.", "human_answers": ("Es peatonal.",) if dialogue else (),
        "final_stage": "E1" if dialogue else "E0", "reserve_top_n": ids,
        "last_valid_ranking": {"results": rows},
    }}
    calls = []
    osm_order = (*ids[:9], ids[10], ids[9], *ids[11:])

    def osm_stage(received):
        assert received is handoff
        calls.append("osm")
        return OptionalStage(osm_order, dict.fromkeys(ids, 0), {})

    def vlm_stage(received, previous):
        assert received is handoff
        calls.append("vlm")
        previous_order = previous.candidate_order if previous is not None else ids
        return OptionalStage(previous_order, dict.fromkeys(ids, 0), {}, "no_photos")

    result = run_refinements(handoff, RefinementModules(dialogue, osm, vlm), osm=osm_stage, vlm=vlm_stage)
    assert result["final_order"] == (osm_order if osm else ids)
    assert result["visible_top10"] == result["final_order"][:10]
    assert result["execution_states"]["vlm"] == ("fallback" if vlm else "disabled")
    assert calls == [name for name, enabled in (("osm", osm), ("vlm", vlm)) if enabled]
