"""Condiciones de reutilización de una revisión que ya liberó sus recursos."""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from uuid import uuid4

import pytest

from backend.atlas_api.dialogue_personal_question_review import make_receipt
from scripts import development_review_cache as cache
from scripts.development_review_binding import review_source
from scripts.personal_8080_case import substitute_once
from scripts.personal_review_runtime import build_plan, custody, MODEL_REVISION, IMAGE
from scripts.personal_review_worker import IDENTITY
from src.tfg_phase0.dialogue_text_blocks import digest


@pytest.fixture()
def pair(tmp_path):
    scope = dict(contract_version="dq-flexible-directed-question-review-v1", reviewer=IDENTITY,
                 ground_truth_used=False, admission_policy=cache.POLICY, operation_id=str(uuid4()),
                 description_initial="Veo una fuente.", previous_turns=[], images=[dict(image_ref="v1", sha256="d"*64)],
                 projection=dict(contract_version="dq-pilot-flexible-round-v1", request_id=str(uuid4()),
                                 request_sha256="b"*64, native_output_sha256="f"*64, panel_sha256="5"*64,
                                 round=1, ranking_sha256="1"*64, clarifications=[],
                                 public_question="¿De qué color es la fuente?", main_question="¿De qué color es la fuente?"))
    scope["round_sha256"] = digest(scope["projection"])
    (tmp_path/"input").mkdir()
    files = {"model": "a"*64}
    for key, name in (("dialogue", "input/dialogue.json"), ("panel", "input/panel.jpg"), ("worker", "worker.py")):
        (tmp_path/name).write_text(key)
        files[key] = cache.fingerprint(tmp_path/name)
    source = str(uuid4())
    expected = dict(session_id=source, operation_id=str(uuid4()), component="personal_question_review", mode="real",
                    review_request_sha256=digest(scope), model_revision=MODEL_REVISION, image_refs=["v1"],
                    configuration_sha256=digest(files), policy_sha256=custody.POLICY_SHA256)
    plan = build_plan(expected, files=files, image_id=IMAGE)
    op = plan["operation_sha256"]
    lease = dict(operation_sha256=op)
    post = dict(lease_operation_sha256=op, resource_release_verified=True, policy_compliant=True,
                exclusive_lease_verified=True, worker_close_verified=True, timed_out=False, cuda_pids=[],
                policy_sha256=plan["policy_sha256"], dq_post_exit=dict(cgroup_state="removed"))
    result = dict(reviewer=IDENTITY, code="B", basis="La fuente está identificada.")
    terminal = dict(operation_sha256=op, postflight_sha256=digest(post), result=result, status="SUCCEEDED")
    raw = custody.native_bytes(dict(terminal_sha256=digest(terminal), lease=lease, cgroup_state="removed"))
    (tmp_path/(op+".release.json")).write_bytes(raw)
    proof = dict(operation_sha256=op, release_sha256=sha256(raw).hexdigest())
    entry = dict(session=source, scope=scope, intent=dict(plan=plan, lease=lease),
                 receipt=make_receipt(scope,result,proof,31.0), decision=dict(terminal=terminal, postflight=post))
    key = cache.verify_entry(entry, tmp_path, make_receipt)
    target = deepcopy(scope)
    target["operation_id"] = str(uuid4())
    target["projection"].update(request_id=str(uuid4()), request_sha256="4"*64)
    target["round_sha256"] = digest(target["projection"])
    args = dict(lease_root=tmp_path, worker=tmp_path/"worker.py", work=tmp_path, make_receipt=make_receipt,
                assets=dict(model=files["model"]), model=MODEL_REVISION, image=IMAGE, policy=custody.POLICY_SHA256)
    return {key:entry}, target, args


def test_transport_does_not_change_verdict(pair):
    index, target, args = pair
    result, proof = cache.lookup(index, target, **args)
    assert result["code"] == "B" and proof["projection"] == cache.VERSION
    assert "operation_sha256" not in proof and "release_sha256" not in proof
    assert proof["source_session"] == next(iter(index.values()))["session"]


@pytest.mark.parametrize("kind", ["previous_turns", "description_initial", "images", "round", "panel_sha256",
                                  "ranking_sha256", "native_output_sha256", "assets", "worker", "model",
                                  "image", "policy", "input/panel.jpg", "input/dialogue.json", "literal"])
def test_any_semantic_or_execution_difference_misses(pair, kind):
    index, scope, args = pair
    if kind == "literal":
        scope["projection"].update(public_question="¿Qué forma tiene?", main_question="¿Qué forma tiene?")
    elif kind in scope["projection"]:
        scope["projection"][kind] = 2 if kind == "round" else "0"*64
    elif kind in scope:
        scope[kind] = ["otro valor"]
    elif kind in ("input/panel.jpg", "input/dialogue.json", "worker"):
        (args["worker"] if kind == "worker" else args["work"]/kind).write_text("distinto")
    elif kind == "assets":
        args["assets"]["model"] = "e"*64
    else:
        args[kind] = "diferente"
    scope["round_sha256"] = digest(scope["projection"])
    assert cache.lookup(index, scope, **args) is None


@pytest.mark.parametrize("kind", ["result", "policy", "lease", "release", "postflight", "outside",
                                  "same", "projected", "fake", "unbound", "index"])
def test_invalid_proof_is_not_a_cache_miss(pair, kind):
    index, scope, args = pair
    entry = next(iter(index.values()))
    if kind == "result":
        entry["decision"]["terminal"]["result"]["code"] = "A"
    elif kind == "policy":
        entry["intent"]["plan"]["policy_sha256"] = "0"*64
    elif kind == "lease":
        entry["intent"]["lease"]["operation_sha256"] = "1"*64
    elif kind == "release":
        next(args["lease_root"].glob("*.release.json")).write_text("{}")
    elif kind == "postflight":
        entry["decision"]["postflight"]["worker_close_verified"] = False
    elif kind == "outside":
        scope["ground_truth_used"] = True
    elif kind == "same":
        scope["operation_id"] = entry["scope"]["operation_id"]
    elif kind == "projected":
        entry["receipt"]["runtime"]["projection"] = cache.VERSION
    elif kind == "fake":
        entry["scope"]["description_initial"] = "Otra plaza"
    elif kind == "unbound":
        scope["projection"]["main_question"] = "¿Otra?"
    elif kind == "index":
        entry["receipt"]["reviewer"] = "intruso"
    with pytest.raises(ValueError):
        cache.lookup(index,scope,**args)


def test_native_branch_and_projection_must_be_verified():
    path = Path(__file__).resolve().parents[4]/"backend/atlas_api/dialogue_personal_question_review.py"
    source = review_source(path.read_text(), substitute_once).decode()
    assert source.count("project_review(case, sid, scope, work, make_receipt)") == 2
    assert "result, proof = infer(" in source and 'native["terminal_sha256"]' in source
    assert 'helper["build_sheet"]' in source
    with pytest.raises(ValueError):
        review_source(source, substitute_once)
