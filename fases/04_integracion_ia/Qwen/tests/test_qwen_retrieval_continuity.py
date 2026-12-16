from threading import Event, RLock
from types import SimpleNamespace

import pytest

from backend.atlas_api import dialogue_continuity_view as view
from src.tfg_phase0 import qwen_cartographic_normalization as normalization
from src.tfg_phase0 import qwen_retrieval_continuity as continuity


@pytest.mark.parametrize("source,units,category", [
    ("Hay un banco.", ["There is a bank."], "ambiguity"),
    ("Distingo la ventana. No distingo la ventana.",
     ["I distinguish the window.", "I cannot distinguish the window."], "contradiction"),
    ("Veo una puerta roja. Distingo una voluta irisada.",
     ["I see a green door.", "I distinguish an iridescent volute."], "semantic_error"),
])
def test_usable_semantic_failures_continue_with_the_original_diagnostic(source, units, category):
    strict = normalization._verdict(source, units, [], {}, source_bound=True)
    verdict = continuity.decide(strict, source, units, [], {}, normalization._verdict)
    assert verdict["decision"] == "continue_with_warning"
    assert verdict["category"] == category
    assert verdict["comparator"] == strict


def test_invalid_output_is_still_terminal():
    strict = normalization.UNAVAILABLE
    assert continuity.decide(strict, "Veo una puerta.", [], [], {}, normalization._verdict) == strict


def test_usable_redundant_answer_continues():
    source, unit = "Veo una puerta.", "I see a door."
    prior, active = [source], {"0.1": unit}
    strict = normalization._verdict(source, [unit], prior, active, source_bound=True)
    assert strict["decision"] == "keep_previous"
    verdict = continuity.decide(strict, source, [unit], prior, active, normalization._verdict)
    assert verdict["decision"] == "continue_with_warning"
    assert verdict["reason"] == "REDUNDANT_TURN"


def test_warning_from_prior_turn_keeps_ct2l_ranking_without_running_refinements():
    rows = [{"candidate_id": str(i)} for i in range(12)]
    ranking = {"round": 1, "ranking": {"results": rows}}
    session = {"qwen_units_prompt_version": continuity.UNITS_VERSION,
               "interactive_modules": {"osm": True, "vlm": True},
               "text_admissions": {"0": {"final_verdict": {"decision": "continue_with_warning"}},
                                   "1": {"final_verdict": {"decision": "admit"}}},
               "rankings": [ranking]}
    store = SimpleNamespace(
        lock=RLock(), build_final_ranking=lambda latest, top: {"results": top},
        transition=lambda state, status, code: state.update(status=status, stop_code=code),
    )
    assert view.finish_with_text_guard(store, session, Event(), "USER_FINISHED")
    assert session["status"] == "completed" and session["final_ranking"]["results"] == rows[:10]
    session["text_admissions"].pop("0")
    assert not view.finish_with_text_guard(store, session, Event(), "USER_FINISHED")
