from datetime import datetime, timedelta, timezone
from hashlib import sha256
from threading import Event
from types import SimpleNamespace
from uuid import uuid4

import pytest

from backend.atlas_api import dialogue_ct2l_exact as exact
from backend.atlas_api import dialogue_ordinary as ordinary
from backend.atlas_api.dialogue_pgx_projection import CT2L_CPU_PROFILE, ReleasedProjection
from backend.atlas_api.dialogue_workers import StageStopped, operation_for
from scripts import pgx_native_ct2l as ct2l
from src.tfg_phase0 import dialogue_text_blocks as blocks


def native_plan(operation, payload, assets):
    text = payload["query"]["text"]
    inputs = {**{name: payload[name] for name in exact.ADMISSION}, "text": text, "profile": ct2l.CPU_PROFILE,
              "text_sha256": blocks.text_digest(text), "assets": assets,
              "candidate_order_sha256": "a" * 64, "embedding_sha256": "b" * 64}
    expected = ordinary.NativeWorkers.expected(operation, "crosstext2loc", {"identity": "fixture"},
                                               "fixture-revision", "a" * 64, ct2l.visual.POLICY_SHA256, inputs)
    return expected, ct2l.build(expected, files=ct2l.QUALIFIED_ASSETS, image_id=None)


@pytest.fixture(params=[1, 2, 3])
def fixture(tmp_path, request):
    worker = ordinary.OrdinaryWorkers.__new__(ordinary.OrdinaryWorkers)
    worker.workspace = tmp_path
    worker.packets = tmp_path / "packets"
    worker.lease = SimpleNamespace(root=tmp_path / "lease")
    worker.packets.mkdir()
    worker.lease.root.mkdir()
    ids = tuple(f"fixture-{number:04}" for number in range(1671))
    catalog = {"gallery_id": "development-fixture", "candidate_count": len(ids)}
    worker.project_result = ReleasedProjection(SimpleNamespace(ids=ids, area={"catalog_identity": catalog}, seal="a" * 64),
                                               require_cpu=True)
    admission = {"admitted_units": [], "final_verdict": {"decision": "keep_previous"}}
    payload = {"query": {"text": "I see a door."}, "catalog_identity": catalog,
               **dict.fromkeys(exact.ADMISSION, "c" * 64), "text_admission_sha256": blocks.digest(admission)}
    session_id = str(uuid4())
    earlier = operation_for(session_id, "retrieval", request.param - 1, "supervised", payload)
    current = operation_for(session_id, "retrieval", request.param, "supervised", payload)
    assets = {name: {"path": str(tmp_path / name), "sha256": fingerprint}
              for name, fingerprint in ct2l.QUALIFIED_ASSETS.items()}
    previous, previous_plan = native_plan(earlier, payload, assets)
    expected, plan = native_plan(current, payload, assets)
    previous_key = blocks.digest(previous)
    source = worker.packets / previous_key
    (source / "execution").mkdir(parents=True)
    (worker.workspace / "native-state" / previous_key).mkdir(parents=True)
    runtime = tmp_path / "runtime"
    runtime.mkdir()
    (runtime / "clip.py").write_text("# packaged tokenizer")

    def mount(folder):
        return {"contract": "mount-fixture", "bindings": [
            {"source": str(runtime), "target": str(runtime), "type": "tree"},
            {"source": str(folder / "pending.json"), "target": str(folder / "pending.json"), "type": "file"},
        ], "devices": [], "entry": "/fixed/ct2l", "entry_sha256": "e" * 64, "bootstrap_sha256": "c" * 64,
            "isolation": "/fixed/isolation.py", "isolation_sha256": "d" * 64, "python": "/fixed/python",
            "negative_paths": [], "arguments": ["--worker", str(folder), "/fixed"]}

    rows = [{"candidate_id": cid, "rank": rank, "cosine_similarity": 1 - rank / 2000,
             "latitude": 40.4, "longitude": -3.7} for rank, cid in enumerate(ids, 1)]
    ranking = {"text_sha256": previous["input"]["text_sha256"], "rows": rows, "reserve": rows[:50], "top_k": rows[:10]}
    postflight = {"resource_release_verified": True, "policy_compliant": True, "cuda_pids": [],
                  "dq_post_exit": {"cgroup_state": "removed"}, "process": {"execution_id": "parent"}}
    terminal = {"contract_version": "atlas-pgx-ct2l-native-terminal/v1", "operation_id": earlier["operation_id"],
                "operation_sha256": previous_key, "status": "SUCCEEDED", "ranking_sha256": blocks.digest(ranking),
                "runtime_profile": CT2L_CPU_PROFILE, "release_verified": True, "postflight_sha256": blocks.digest(postflight)}
    release = {"lease": {"operation_id": earlier["operation_id"], "operation_sha256": previous_key,
                         "session_id": previous["session_id"]}, "cgroup_state": "removed", "execution_id": "parent",
               "terminal_sha256": blocks.digest(terminal), "postflight_sha256": blocks.digest(postflight)}
    release_path = worker.lease.root / f"{previous_key}.release.json"
    ordinary.seal(release_path, release)
    ordinary.seal(source / "pending.json", {"expected": previous, "plan": previous_plan})
    ordinary.seal(source / "execution/ranking.json", ranking)
    ordinary.seal(worker.workspace / "native-state" / previous_key / "decision.json",
                  {"terminal": terminal, "postflight": postflight})
    ordinary.seal(worker.workspace / f'{earlier["operation_id"]}.packet.json', {"operation": earlier, "native": previous_key})
    dependencies = worker.ct2l_dependencies(previous, previous_plan, blocks.canonical_bytes(mount(source)), source)
    result = worker.project_result(earlier, payload, {"ranking": ranking, "runtime_profile": CT2L_CPU_PROFILE})
    recorded = {"ct2l_dependencies": dependencies, "dispatch_release": {
        "status": "SUCCEEDED", "terminal_sha256": blocks.digest(terminal),
        "release_sha256": sha256(release_path.read_bytes()).hexdigest(),
    }}
    state = {"text_admissions": {str(current["round"]): admission}, "workers": [{"operation": earlier, "status": "SUCCEEDED",
             "terminal": {**earlier, "released": True, "status": "SUCCEEDED", "result": result, "telemetry": recorded}}]}
    worker.snapshot = lambda: state
    worker.authority = SimpleNamespace(permission={"expires_at": (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat()},
        issue=lambda *args: {"budget": {"timeout_s": ct2l.TIMEOUT, "memory_bytes": ct2l.MEMORY_MAX}})
    worker.mounts = SimpleNamespace(materialize=lambda **_: blocks.canonical_bytes(mount(worker.packets / blocks.digest(expected))))
    worker.materialize = lambda *args: (expected, plan)
    return SimpleNamespace(worker=worker, payload=payload, operation=current, expected=expected, plan=plan, state=state,
                           result=result, ranking=ranking, runtime=runtime, mount=mount, release=release,
                           release_path=release_path, folder=worker.packets / blocks.digest(expected))


def test_ordinary_dispatch_reuses_exact_cpu_ranking_and_replays_its_receipt(fixture, monkeypatch):
    monkeypatch.setattr(ct2l, "Adapter", lambda *a, **k: pytest.fail("No se debe abrir un CT2L nuevo"))
    result = fixture.worker.run(fixture.operation, fixture.payload, Event())
    assert result.result == fixture.result
    assert result.telemetry["ct2l_exact_reuse"]["native_launches"] == 0
    assert result.telemetry["ct2l_exact_reuse"]["model_forwards"] == 0
    assert result.telemetry["ct2l_exact_reuse"]["destination"] == fixture.operation
    assert not (fixture.folder / "dispatch-intent.json").exists()
    replay = fixture.worker.run(fixture.operation, fixture.payload, Event())
    assert replay.result == result.result
    assert replay.telemetry["ct2l_exact_reuse"] == result.telemetry["ct2l_exact_reuse"]
    assert replay.telemetry["dispatch_release"] == result.telemetry["dispatch_release"]
    (fixture.runtime / "clip.py").write_text("# changed tokenizer")
    with pytest.raises(StageStopped) as error:
        fixture.worker.run(fixture.operation, fixture.payload, Event())
    assert error.value.code == "COMPOUND_REUSE_DIVERGENT"


def test_ordinary_dispatch_prepares_physical_ct2l_when_a_dependency_changes(fixture, monkeypatch):
    (fixture.runtime / "clip.py").write_text("# changed tokenizer")
    launches = []

    def run(key, dispatch, cancelled):
        launch = ordinary.read(fixture.folder / "dispatch-intent.json")
        owner = ordinary.read(fixture.folder / "ct2l-start-dependencies.json")
        assert launch == dispatch and owner["plan_sha256"] == blocks.digest(fixture.plan)
        launches.append(key)
        return {"status": "STOPPED_MEMORY", "terminal_sha256": "a" * 64, "release_sha256": "b" * 64}

    monkeypatch.setattr(ct2l, "Adapter", lambda *a, **k: SimpleNamespace(run=run))
    result = fixture.worker.run(fixture.operation, fixture.payload, Event())
    assert result.status == "STOPPED_MEMORY" and launches == [blocks.digest(fixture.expected)]
    assert not (fixture.folder / "ct2l-exact-reuse.json").exists()


@pytest.mark.parametrize("difference", ["embedding", "runtime", "release", "new_observation", "unqualified_scope"])
def test_ordinary_exact_reuse_requires_verified_identical_dependencies(fixture, difference):
    if difference == "embedding":
        fixture.expected["input"]["embedding_sha256"] = "4" * 64
        fixture.expected["input_sha256"] = blocks.digest(fixture.expected["input"])
        fixture.plan = ct2l.build(fixture.expected, files=ct2l.QUALIFIED_ASSETS, image_id=None)
    elif difference == "runtime":
        (fixture.runtime / "clip.py").write_text("# changed tokenizer")
    elif difference == "release":
        fixture.release_path.write_bytes(blocks.canonical_bytes({**fixture.release, "execution_id": "different"}) + b"\n")
    elif difference == "new_observation":
        fixture.state["text_admissions"][str(fixture.operation["round"])]["final_verdict"]["decision"] = "admit"
    else:
        fixture.worker.protected_dispatch = True
    dependencies = fixture.worker.ct2l_dependencies(fixture.expected, fixture.plan,
                                                    blocks.canonical_bytes(fixture.mount(fixture.folder)), fixture.folder)
    assert fixture.worker.exact_ct2l(fixture.operation, fixture.payload, fixture.expected, dependencies) is None
