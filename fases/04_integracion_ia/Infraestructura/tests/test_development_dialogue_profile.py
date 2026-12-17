"""Paridad exigida al volver a abrir un bloque factorial exterior."""
import pytest

from src.tfg_phase0.development_dialogue_profile import TEXT, VERSION, bind_session, verify_session


@pytest.mark.parametrize("mask", range(8))
def test_session_and_attempt_budget(mask):
    state = {"visual_profile":"B_adaptive","visual_minimum":0,"reserve_size":50,"question_policy":VERSION,
             "flexible_units_only":True,"interactive_modules":{"dialogue":bool(mask & 4), "osm":bool(mask & 1),
                                                             "vlm":bool(mask & 2)}}
    before = state["interactive_modules"].copy()
    bind_session(state, units=TEXT, seal="a"*64)
    assert state["interactive_modules"] == before
    assert state["question_maximum_attempts"] == 3 and state["question_visual_token_budget"] == 2000
    assert len(verify_session(state,seal="a"*64)) == 64
    for name,value in (("question_maximum_attempts",2), ("question_reviewer","Codex"),
                       ("qwen_units_prompt_version","unknown"), ("visual_minimum",9),
                       ("automatic_abstention",True), ("question_policy","dq-flexible-admission-v9-clause"),
                       ("dialogue_profile_sha256","b"*64), ("flexible_units_only",False),
                       ("refinement_text_policy",None), ("question_visual_token_budget",1)):
        with pytest.raises(ValueError):
            verify_session({**state,name:value}, seal="a"*64)


@pytest.mark.parametrize("change", ["simulation", "dispatch", "source", "selection", "projection", "parent",
                                    "bounds", "device", "shared", "authorised", "reserve", "top", "positions", "same_count"])
def test_development_selection_is_fail_closed(change):
    from pathlib import Path
    from src.tfg_phase0.development_dialogue_profile import development_selection, validate_selection
    selection = development_selection(Path(__file__).resolve().parents[4])
    from src.tfg_phase0.development_dialogue_profile import SHARED_FILES
    shared = dict.fromkeys(SHARED_FILES, "a"*64)
    profile = dict(selection=selection, simulation_only=True, dispatch_allowed=False,
                   parent_sha256="b"*64, ordinary_ct2l_projection_sha256="c"*64, shared=shared,
                   files={**shared, "src/tfg_phase0/factorial_observer.py":"d"*64,
                          "src/tfg_phase0/factorial_execution.py":"d"*64,
                          "src/tfg_phase0/development_continuity.py":"d"*64,
                          "backend/atlas_api/dialogue_handoff.py":"d"*64})
    validate_selection(profile)
    if change == "simulation":
        profile.pop("simulation_only")
    elif change == "dispatch":
        profile["dispatch_allowed"] = True
    elif change == "source":
        selection["source_sha256"].popitem()
    elif change == "selection":
        profile.pop("selection")
    elif change == "projection":
        profile["ordinary_ct2l_projection_sha256"] = "otro"
    elif change == "parent":
        profile["parent_sha256"] = None
    elif change == "bounds":
        selection["bounds"]["question_per_round"] = 4
    elif change == "device":
        selection["dq_device"] = "cpu"
    elif change == "shared":
        shared["scripts/personal_review_worker.py"] = "e"*64
    elif change == "same_count":
        shared["extra.py"] = shared.pop("src/tfg_phase0/qwen_path_events.py")
        profile["files"]["extra.py"] = "a"*64
    elif change == "authorised":
        selection["campaign_authorized"] = True
    else:
        selection["ct2l"]["output" if change == "top" else change] = 9
    with pytest.raises(ValueError):
        validate_selection(profile)


def test_literal_profile_uses_only_the_qualified_cartographic_lexicon(tmp_path, monkeypatch):
    from pathlib import Path
    from scripts import development_target_profile as recipe

    name = "src.tfg_phase0.qwen_cartographic_lexicon"
    relative = Path("src/tfg_phase0/qwen_cartographic_lexicon.py")
    raw = (Path(__file__).resolve().parents[4] / relative).read_bytes()
    assert recipe.literal_source(name, raw, None) == raw
    with pytest.raises(ValueError, match="partida"):
        recipe.literal_source(name, raw + b"# change", None)
    destination = tmp_path / relative
    destination.parent.mkdir(parents=True)
    destination.write_bytes(raw + b"# change")
    monkeypatch.setattr(recipe, "__file__", str(tmp_path / "scripts/development_target_profile.py"))
    with pytest.raises(ValueError, match="recalificar"):
        recipe.literal_source(name, raw, None)
