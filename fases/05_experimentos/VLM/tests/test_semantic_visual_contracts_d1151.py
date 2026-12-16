import itertools
import json
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator

from research.semantic_visual_contracts_d1151 import (
    SemanticVisualContractError,
    derive_relevance_outcome,
    derive_representativeness_outcome,
    build_association_prediction,
    parse_strict_observation,
    relevance_prompt,
    relevance_task_payload,
    representativeness_task_payload,
    suitability_prompt,
    task_id,
    validate_association_context,
)
from research.semantic_visual_worker_d1151 import process_semantic_generation
from research.visual_signal_infrastructure_d1131 import EvaluatorIdentity
from scripts.run_d1151_semantic_gpu_worker import planned_tasks, validate_privacy


ROOT = Path(__file__).resolve().parents[4]
REL = json.loads((ROOT / "schemas/d115_stable_relevance_observation.schema.json").read_text())
SUIT = json.loads((ROOT / "schemas/d1151_visual_suitability_observation.schema.json").read_text())
CONTEXT = {"association_ref": "A123456789ABC", "association_mode": "STRICT_INTERIOR", "geometry_gate": "SUPPORTED", "ambiguity_gate": "UNIQUE", "geometry_source_sha256": "a" * 64}


def test_relevance_mapping_is_total_over_192_states():
    counts = {"PASS": 0, "FAIL": 0, "ABSTAIN": 0}
    for values in itertools.product(("YES", "NO", "UNCERTAIN"), ("SUFFICIENT", "LIMITED", "ABSENT", "UNCERTAIN"), ("NONE", "PARTIAL", "DOMINANT", "UNCERTAIN"), ("FULL", "PARTIAL", "NONE", "UNKNOWN")):
        observation = dict(zip(("stable_environment_visible", "usable_urban_context", "transient_content_dominance", "observability"), values))
        counts[derive_relevance_outcome(observation).decision] += 1
    assert counts == {"PASS": 2, "FAIL": 4, "ABSTAIN": 186}


def test_representativeness_mapping_is_total_and_exterior_never_passes():
    observations = [dict(zip(("scene_context_scope", "frame_coverage", "observability"), values)) for values in itertools.product(("BROAD", "LOCALIZED", "ABSENT", "UNCERTAIN"), ("SUFFICIENT", "LIMITED", "INSUFFICIENT", "UNCERTAIN"), ("FULL", "PARTIAL", "NONE", "UNKNOWN"))]
    contexts = [{**CONTEXT, "association_mode": mode, "geometry_gate": geometry, "ambiguity_gate": ambiguity} for mode, geometry, ambiguity in itertools.product(("STRICT_INTERIOR", "PROXY_EXTERIOR"), ("SUPPORTED", "LIMITED", "NOT_PASSING"), ("UNIQUE", "NOT_UNIQUE_OR_UNKNOWN"))]
    counts = {"PASS": 0, "FAIL": 0, "ABSTAIN": 0}
    for observation, context in itertools.product(observations, contexts):
        outcome = derive_representativeness_outcome(observation, context)
        counts[outcome.decision] += 1
        if context["association_mode"] == "PROXY_EXTERIOR":
            assert outcome.decision == "ABSTAIN"
    assert counts == {"PASS": 4, "FAIL": 4, "ABSTAIN": 760}


@pytest.mark.parametrize("raw", [" {}", "```json\n{}\n```", "{} trailing", '{"scene_context_scope":"BROAD"}', '{"scene_context_scope":"BROAD","frame_coverage":"SUFFICIENT","observability":"FULL","decision":"PASS"}'])
def test_strict_parser_rejects_adversarial_raw(raw):
    with pytest.raises(SemanticVisualContractError):
        parse_strict_observation(raw, SUIT, expected_keys={"scene_context_scope", "frame_coverage", "observability"})


def test_context_rejects_geographic_and_ranking_fields():
    for key in ("latitude", "candidate_id", "rank", "score", "query_text", "ground_truth"):
        with pytest.raises(SemanticVisualContractError, match="prohibido"):
            validate_association_context({**CONTEXT, key: "x"})


def test_prompts_forbid_geographic_inference_and_model_decisions():
    rel = relevance_prompt().casefold(); rep = suitability_prompt(CONTEXT).casefold()
    assert "no emitas decisión" in rel and "sin inferir lugar" in rel
    assert "no verifiques ni infieras ubicación" in rep and "no emitas decisión" in rep
    assert "candidate_id" not in rep and "latitude" not in rep
    changed=suitability_prompt({**CONTEXT,"ambiguity_gate":"NOT_UNIQUE_OR_UNKNOWN"})
    assert changed==suitability_prompt(CONTEXT)


def test_cache_identity_is_image_only_for_relevance_and_association_aware_for_representativeness():
    shared = {"image_sha256": "1" * 64, "evaluator_identity": {"id": "e"}, "schema_sha256": "2" * 64, "prompt_sha256": "3" * 64, "generation_sha256": "4" * 64, "preprocessing_sha256": "5" * 64, "policy_sha256": "6" * 64}
    rel = task_id(relevance_task_payload(**shared))
    assert rel == task_id(relevance_task_payload(**shared))
    first = task_id(representativeness_task_payload(**shared, context=CONTEXT))
    second = task_id(representativeness_task_payload(**shared, context={**CONTEXT, "association_ref": "AABCDEF123456"}))
    assert first != second and first != rel


def test_association_prediction_records_context_usage_honestly():
    shared = {"image_sha256": "1" * 64, "evaluator_identity": {"id": "e"}, "schema_sha256": "2" * 64, "prompt_sha256": "3" * 64, "generation_sha256": "4" * 64, "preprocessing_sha256": "5" * 64, "policy_sha256": "6" * 64}
    payload = representativeness_task_payload(**shared, context=CONTEXT)
    identity = {"evaluator_id":"d1151-qwen-conditional-visual-suitability","evaluator_version":"1.0.0","model_id":"Qwen/Qwen3-VL-8B-Instruct","revision":"0c351dd01ed87e9c1b53cbc748cba10e6187ff3b","weight_sha256":["a"*64]*4,"prompt_sha256":"b"*64,"observation_schema_sha256":"c"*64,"generation_sha256":"d"*64,"preprocessing_sha256":"e"*64,"policy_sha256":"f"*64,"candidate_context_used":True,"geometry_used":True,"ground_truth_used":False,"query_text_used":False,"rankings_used":False}
    prediction = build_association_prediction(candidate_ref="C123456789ABC",image_ref="I123456789ABC",image_sha256="1"*64,context=CONTEXT,outcome=derive_representativeness_outcome({"scene_context_scope":"BROAD","frame_coverage":"SUFFICIENT","observability":"FULL"},CONTEXT),evaluator_identity=identity,task_payload=payload,source="executed",cache_entry_sha256="0"*64)
    schema=json.loads((ROOT/"schemas/d1151_association_prediction.schema.json").read_text());Draft202012Validator(schema).validate(prediction)
    assert prediction["evaluator_identity"]["candidate_context_used"] is True


def test_frozen_fixture_plans_exactly_50_plus_27_calls_without_privacy_leak():
    fixture=json.loads(Path('/tmp/opencode/d1151-semantic-fixture-v1/fixture.json').read_text());validate_privacy(fixture);tasks=planned_tasks(fixture)
    assert len(tasks)==77 and sum(x["dimension"]=="stable_urban_relevance" for x in tasks)==50 and sum(x["dimension"]=="cell_representativeness" for x in tasks)==27
    assert all(x["association_context"] is None for x in tasks[:50])


def test_terminal_persistence_for_relevance_and_association(tmp_path):
    rel_identity=EvaluatorIdentity('d1151-qwen-stable-relevance','1.0.0','fixture',('stable_urban_relevance',),None,None,None,None,'1'*64,None,'2'*64,'3'*64,False,True)
    rel_raw=json.dumps({"stable_environment_visible":"YES","usable_urban_context":"SUFFICIENT","transient_content_dominance":"NONE","observability":"FULL"},separators=(',',':'))
    rel=process_semantic_generation(dimension='stable_urban_relevance',raw=rel_raw,output_tokens=20,max_new_tokens=96,termination_reason='eos',decoder_metrics={},candidate_id='c',image_id='i',image_sha256='1'*64,schema=REL,evaluator=rel_identity,output_root=tmp_path/'rel')
    assert rel['outcome']['decision']=='PASS' and (tmp_path/'rel/observation.json').is_file()
    identity={"evaluator_id":"d1151-qwen-conditional-visual-suitability","evaluator_version":"1.0.0","model_id":"Qwen/Qwen3-VL-8B-Instruct","revision":"0c351dd01ed87e9c1b53cbc748cba10e6187ff3b","weight_sha256":["a"*64]*4,"prompt_sha256":"b"*64,"observation_schema_sha256":"c"*64,"generation_sha256":"d"*64,"preprocessing_sha256":"e"*64,"policy_sha256":"f"*64,"candidate_context_used":True,"geometry_used":True,"ground_truth_used":False,"query_text_used":False,"rankings_used":False}
    shared={"image_sha256":"1"*64,"evaluator_identity":{"id":"e"},"schema_sha256":"2"*64,"prompt_sha256":"3"*64,"generation_sha256":"4"*64,"preprocessing_sha256":"5"*64,"policy_sha256":"6"*64};payload=representativeness_task_payload(**shared,context=CONTEXT);raw=json.dumps({"scene_context_scope":"BROAD","frame_coverage":"SUFFICIENT","observability":"FULL"},separators=(',',':'))
    rep=process_semantic_generation(dimension='cell_representativeness',raw=raw,output_tokens=15,max_new_tokens=96,termination_reason='eos',decoder_metrics={},candidate_id='C123456789ABC',image_id='I123456789ABC',image_sha256='1'*64,schema=SUIT,evaluator=identity,output_root=tmp_path/'rep',association_context=CONTEXT,association_task_payload=payload)
    assert rep['outcome']['decision']=='PASS' and json.loads((tmp_path/'rep/prediction.json').read_text())['contract_version']=='d1151-association-prediction-v1'
