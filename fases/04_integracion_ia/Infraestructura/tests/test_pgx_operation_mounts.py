from importlib import import_module
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from uuid import uuid4

import pytest

from scripts.pgx_materialize_operation_mount import DQ_DOCUMENTS, OperationMounts, binding, visual_inputs
from scripts.pgx_mount_worker import DEVICES, worker_environment
from scripts.pgx_publish_reserved_operation import advance, publish
from scripts.prepare_pgx_runtime_bindings import operation_profile_bindings
from src.tfg_phase0.append_jsonl_checkpoint import canonical_bytes
from src.tfg_phase0.pgx_derived_ledger import DerivedLedger
from src.tfg_phase0.pgx_native_control_candidate import RegisteredLaunch
from src.tfg_phase0.pgx_native_session import bound_native_session, visual_operation_id
from src.tfg_phase0.pgx_operational_registry import OperationalRegistry
from src.tfg_phase0.pgx_supervisor_dispatch import Denied, decode, digest


@pytest.fixture
def root():
    # El bootstrap reserva /tmp. Los destinos de la fixture también deben respetarlo.
    with TemporaryDirectory(prefix="atlas-mount-test-", dir="/var/tmp") as folder:
        yield Path(folder)


def store(path, body):
    raw = body if isinstance(body, bytes) else canonical_bytes(body) + b"\n"
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    path.write_bytes(raw)
    path.chmod(0o600)
    return sha256(raw).hexdigest()


def test_visual_worker_uses_a_torchinductor_cache_inside_private_tmp(monkeypatch):
    monkeypatch.setenv("TORCHINDUCTOR_CACHE_DIR", "/home/operator/cache")
    environment = worker_environment("/atlas/scripts/qwen_vl_gb10_supervised.py")

    assert environment["TORCHINDUCTOR_CACHE_DIR"] == "/tmp/atlas-torchinductor"
    assert environment["HOME"] == environment["TMPDIR"] == "/tmp"
    assert environment["HF_HUB_OFFLINE"] == environment["TRANSFORMERS_OFFLINE"] == "1"
    assert "TORCHINDUCTOR_CACHE_DIR" not in worker_environment("/atlas/scripts/pgx_native_qwen.py")


def test_visual_mount_binds_ordered_views_to_native_uuid(root):
    session, parent = str(uuid4()), str(uuid4())
    runtime = root / "runtime"
    python, entry = runtime / "bin/python", runtime / "scripts/qwen_vl_gb10_supervised.py"
    model, runner, cache = root / "checkpoint", runtime / "scripts/run_visual_fixture_v4.py", runtime / "cache.py"
    targets = {model / "model.safetensors.index.json", runner, cache}
    profile = {"python": str(python), "entry": str(entry), "native_runtime": str(runtime), "entry_sha256": "2" * 64,
               "bindings": [binding(path) for path in sorted({python, entry, *targets})]}
    staging = root / "packet"
    staging.mkdir(mode=0o700)
    files, fixture_ids = {}, []
    for view in ("00", "01"):
        path = staging / "views" / view
        photo = view.encode()
        fingerprint = store(path / "photo.jpg", photo)
        fixture = {"request": {}, "claims": {"claims": [{"claim_id": "material"}]},
                   "associations": [{"image_sha256": fingerprint}]}
        fixture_ids.append("interactive-v4-" + digest(fixture))
        fixture["fixture_id"] = fixture_ids[-1]
        review = {"fixture_id": fixture_ids[-1], "review_status": "complete",
                  "records": [{"claim": fixture["claims"]["claims"][0], "decision": "approved"}]}
        assets = {"assets": [{"logical_path": "photo.jpg", "sha256": fingerprint, "size_bytes": len(photo)}]}
        files.update({str(path / label): store(path / label, body) for label, body in {
            "fixture.json": fixture, "assets.json": assets, "review.json": review, "quality-policy.json": {},
        }.items()})
        files[str(path / "photo.jpg")] = fingerprint
    store(staging / "views" / "02" / "photo.jpg", b"extra not registered")
    batch = digest([parent, "gb10_ats_joint", fixture_ids])
    req = {"profile": "gb10_ats_joint", "views": ["00", "01"], "parent_operation_id": parent,
           "operation_input_sha256": "1" * 64, "batch_sha256": batch, "checkpoint": str(model),
           "runner": str(runner), "cache": str(cache), "independent_runtime": {"python": str(python)}}
    expected = {"session_id": "dq-iterative-" + session, "operation_id": visual_operation_id(batch),
                "component": "qwen3_vl_final", "stage": "E0", "mode": "real",
                "input": req, "input_sha256": digest(req)}
    folder = root / "packets" / digest(expected)
    folder.parent.mkdir(mode=0o700)
    staging.rename(folder)
    files = {str(folder / Path(name).relative_to(staging)): pin for name, pin in files.items()}
    plan = {"contract_version": "atlas-vlm-ats-one-shot-plan-v1", "profile": req["profile"],
            "maximum_launches": 1, "retries": 0, "cgroup_memory_max": 32 * 2**30, "timeout_seconds": 480,
            "files": {**files, str(entry): "2" * 64}, "operation_sha256": digest(expected),
            "independent_runtime": req["independent_runtime"]}
    assert bound_native_session("vlm-batch", expected, session) == expected["session_id"]
    assert {row["source"] for row in visual_inputs(folder, expected, plan, profile=profile, uid=os.geteuid(),
                                                   targets=targets)} == set(files)
    close = entry.with_name("pgx_cuda_context_close.py")
    close_request = {**req, "explicit_cuda_close": True}
    close_expected = {**expected, "input": close_request, "input_sha256": digest(close_request)}
    close_plan = {**plan, "operation_sha256": digest(close_expected),
                  "files": {**plan["files"], str(close): "7" * 64}}
    with pytest.raises(Denied, match="PGX_MOUNT_VISUAL_PROFILE_DIVERGENT"):
        visual_inputs(folder, close_expected, close_plan, profile=profile, uid=os.geteuid(), targets=targets)
    with pytest.raises(Denied, match="PGX_MOUNT_VISUAL_PROFILE_DIVERGENT"):
        visual_inputs(folder, close_expected, plan, profile=profile, uid=os.geteuid(), targets=targets | {close})
    assert {row["source"] for row in visual_inputs(folder, close_expected, close_plan, profile=profile,
                                                   uid=os.geteuid(), targets=targets | {close})} == set(files)
    store(folder / "pending.json", {"expected": expected, "plan": plan})
    approval_hash = store(folder / "authorization.operator.json", {"approved_sha256": "5" * 64})
    config = root / "visual-config.json"
    profiles = dict.fromkeys(("qwen-text", "ct2l-text", "dq-question", "vlm-batch"), profile)
    pin = store(config, {"packets": str(folder.parent), "bootstrap_sha256": "3" * 64,
                         "isolation": str(runtime / "isolation.py"), "isolation_sha256": "6" * 64,
                         "profiles": profiles, "negative_paths": [str(root / "hidden")]})
    builder = OperationMounts(config, pin, publisher_uid=os.geteuid(), packet_uid=os.geteuid())
    _, raw = builder.build(session=session, profile="vlm-batch", expected=expected, plan=plan,
                           native_approval_sha256=approval_hash)
    assert decode(raw)["arguments"] == [str(folder), str(runtime), "--pgx-mounted-vlm"]
    with pytest.raises(Denied, match="PGX_NATIVE_SESSION_DIVERGENT"):
        bound_native_session("vlm-batch", expected, str(uuid4()))
    with pytest.raises(Denied, match="PGX_NATIVE_SESSION_DIVERGENT"):
        bound_native_session("vlm-batch", {**expected, "operation_id": str(uuid4())}, session)
    other_batch = digest([parent, "gb10_ats_joint", list(reversed(fixture_ids))])
    reordered = {**req, "batch_sha256": other_batch}
    with pytest.raises(Denied, match="PGX_MOUNT_VISUAL_BATCH_DIVERGENT"):
        visual_inputs(folder, {**expected, "input": reordered, "input_sha256": digest(reordered)}, plan,
                      profile=profile, uid=os.geteuid(), targets=targets)
    store(folder / "views" / "01" / "photo.jpg", b"photo bytes changed")
    with pytest.raises(Denied, match="PGX_MOUNT_PACKET_DIVERGENT"):
        visual_inputs(folder, expected, plan, profile=profile, uid=os.geteuid(), targets=targets)


def assert_protected_preflight(root, session, expected, plan, approval_hash, mount):
    template = Path(__file__).resolve().parents[4] / "config/development_centre_trajectory_scope_v2.json"
    document = decode(template.read_bytes())
    slots = {stage["id"] for stage in document["stage_order"]}
    document.update(session_id=session, status="SEALED_FOR_APPROVAL",
                    fixed_inputs={name: "1" * 64 for stage in document["stage_order"]
                                  for name in stage["requires"] if name not in slots})
    now = datetime.now(timezone.utc)
    permission = {"session_id": session, "manifest_sha256": digest(document), "approved": True,
                  "authority_sha256": "2" * 64, "expires_at": (now + timedelta(hours=2)).isoformat()}
    state, operations, bindings = (root / name for name in ("ledger", "operations", "bindings"))
    state.mkdir(mode=0o700)
    for path in (operations, bindings):
        path.mkdir(mode=0o700)
        path.chmod(0o2750)
    material = {"profile": "qwen-text", "input_sha256": "5" * 64, "plan_sha256": digest(plan),
                "native_operation_sha256": digest(expected), "native_approval_sha256": approval_hash,
                "mount_sha256": sha256(mount).hexdigest()}
    ledger = DerivedLedger(state, document, permission, approved_manifest=permission["manifest_sha256"],
                           approved_permission=digest(permission), custody_sha256="1" * 64,
                           materialize=lambda *_: material, verify_result=None)
    envelope = {"operation_id": expected["operation_id"], "session_id": session, "stage": "text", "round": 0,
                "source": "supervised", "input_sha256": material["input_sha256"]}
    document_file, permission_file = root / "approved-document.json", root / "approved-permission.json"
    store(document_file, document)
    store(permission_file, permission)
    descriptor = {"document": str(document_file), "permission": str(permission_file), "state": str(state),
                  "approved_manifest": digest(document), "approved_permission": digest(permission),
                  "custody_sha256": "1" * 64, "operations": str(operations), "bindings": str(bindings),
                  "packets": str(root / "packets"), "packet_uid": os.geteuid(), "slot": "qwen-e0", "envelope": envelope}
    with pytest.raises(Denied, match="PGX_DERIVATION_AUTHORITY_DIVERGENT"):
        publish({**descriptor, "approved_permission": "0" * 64}, custodian_uid=os.geteuid())
    batch = {"contract": "atlas-custodian-reservation/v1", "issuer_sha256": permission["authority_sha256"],
             "config": descriptor, "material": material}
    with pytest.raises(Denied, match="AUTHORITY"):
        advance(batch, custodian_uid=os.geteuid(), expected_sha256="0"*64)
    assert not list(state.glob("*.issued.json"))
    result = advance(batch, custodian_uid=os.geteuid(), expected_sha256=digest(batch))
    assert advance(batch, custodian_uid=os.geteuid(), expected_sha256=digest(batch)) == result
    assert publish(descriptor, custodian_uid=os.geteuid()) == result
    assert ledger._read(state / "qwen-e0.issued.json")["material"] == material
    registry = OperationalRegistry(SimpleNamespace(operations={}), operations, publisher_uid=os.geteuid(),
                                   authority_sha256=digest(permission))
    resolver = RegisteredLaunch(registry, packets=root / "packets", packet_uid=os.geteuid(),
                                lease_root=root / "lease", bootstrap=root / "bootstrap.py", bootstrap_sha256="3" * 64,
                                caller_namespaces=(), probe=lambda *args: args[-1] == decode(mount))
    native_id, probe = resolver.preflight(session, result["operation_sha256"])
    assert native_id == expected["operation_id"] and probe()


@pytest.mark.parametrize("profile,component,cpu,supervised_close", [
    ("qwen-text", "qwen", False, False), ("ct2l-text", "crosstext2loc", False, False),
    ("ct2l-text", "crosstext2loc", True, False), ("dq-question", "dq_pilot", False, False),
    ("dq-question", "dq_pilot", False, True), ("f53-extraction", "qwen", False, False),
])
def test_materializes_only_the_bound_profile_and_operation(root, profile, component, cpu, supervised_close):
    session, native_id = str(uuid4()), str(uuid4())
    runtime_root = root / "runtime"
    checkpoint = root / "checkpoint"
    python, entry = runtime_root / "venv/bin/python", runtime_root / "scripts/entry.py"
    if cpu:
        entry = entry.with_name("qualify_ordinary_ct2l_cpu.py")
    if profile == "f53-extraction":
        entry = entry.with_name("qwen_gb10_supervised_text.py")
    if supervised_close:
        entry = entry.with_name("pgx_native_dq_worker.py")
    worker = runtime_root / "scripts/run_dq_pilot17_generic_worker.py"
    outcome = runtime_root / "schemas/dq_pilot_host_outcome_v1.schema.json"
    manifest = checkpoint / "atlas-checkpoint-manifest.json"
    index = checkpoint / "model.safetensors.index.json"
    logical = runtime_root / "carto-logical/manifest.json"
    physical = runtime_root / "carto-physical/manifest.json"
    plan = {"files": {}}
    expected = {"mode": "real", "component": component, "operation_id": native_id,
                "session_id": f"dq-iterative-{session}", "checkpoint": str(checkpoint)}

    statics = [binding(python), binding(entry)]
    if profile == "qwen-text":
        statics.append(binding(index))
        plan["independent_runtime"] = {"python": str(python)}
    if profile == "f53-extraction":
        decoder = runtime_root / "scripts/run_osm_extraction_supervised.py"
        statics.extend(binding(file) for file in (index, checkpoint / "LICENSE", checkpoint / "README.md", decoder))
        inputs = {"execution_timeout_seconds": 480}
        expected.update(stage="E3", input=inputs, input_sha256=digest(inputs), f53_decoder_code=str(decoder),
                        f53_independent_runtime={"python": str(python)}, f53_input_ids_sha256="7" * 64,
                        f53_static_cache={"input_tokens": 30})
        plan.update(profile="gb10_ats_static", contract_version="atlas-f53-ats-one-shot-plan-v1",
                    timeout_seconds=480, cgroup_memory_max=32 * 2**30, maximum_launches=1, retries=0,
                    independent_runtime=expected["f53_independent_runtime"], files={str(decoder): "8" * 64, str(entry): "2" * 64},
                    f53_static_cache=expected["f53_static_cache"], f53_input_ids_sha256="7" * 64)
    if profile == "ct2l-text":
        static = {"identity": profile, "access": "bind_file_ro", "resolved_source": str(physical),
                  "destination": str(logical)}
        inventory = {"operational_static_bindings": {profile: [static]}}
        runtime = {"runtime_profiles": {profile: {"bindings": statics}}}
        statics = operation_profile_bindings(profile, inventory, runtime)
        expected["input"] = {"assets": {"manifest": {"path": str(logical), "sha256": "1" * 64}}}
        plan["files"] = {"manifest": "1" * 64}
        if cpu:
            expected["input"]["profile"] = {"device": "CPU"}
            plan["contract_version"] = "atlas-pgx-ct2l-cpu-qualification/v1"
    if profile == "dq-question":
        statics.extend(binding(file) for file in (worker, outcome, manifest))
        if supervised_close:
            statics.append(binding(entry.with_name("pgx_cuda_context_close.py")))
            plan["files"].update(dq_supervised_close="2" * 64, cuda_context_close="9" * 64)
        expected["session_id"] = f"dq-dev-b-flexible-{native_id}"
        image_bytes = {f"media/I{index}.jpg": f"synthetic-view-{index}".encode() for index in range(1, 10)}
        request = {"images": [{"logical_path": name, "sha256": sha256(raw).hexdigest(), "size_bytes": len(raw)}
                              for name, raw in image_bytes.items()]}
        expected["input"] = {"pgx_session_id": session, "request": request,
                             "request_sha256": sha256(canonical_bytes(request) + b"\n").hexdigest()}

    operation = digest(expected)
    folder = root / "packets" / operation
    folder.mkdir(mode=0o700, parents=True)
    plan["operation_sha256"] = operation
    if profile == "dq-question":
        packet = folder / "packet"
        plan["files"]["host_runtime"] = store(packet / "host-runtime.json", {"independent_runtime": True,
                                                                            "executable": str(python)})
        plan["files"]["host_target"] = store(packet / "host-target.json", {"packet": str(packet),
                                                                          "checkpoint": str(checkpoint),
                                                                          "output": str(folder / "execution")})
        plan["files"]["worker"] = "4" * 64
        for key, (filename, pin) in DQ_DOCUMENTS.items():
            if pin:
                plan["files"][pin] = store(packet / filename, request if key == "request" else {"fixture": key})
        store(packet / "plan.pending.json", {"plan": plan, "plan_sha256": digest(plan),
                                              "approved": False, "gpu_authorized": False})
        for name, raw in image_bytes.items():
            store(packet / name, raw)
        store(packet / "media/unrelated.jpg", b"Never included in the projection")
    store(folder / "pending.json", {"expected": expected, "plan": plan})
    approval_file = folder / "authorization.operator.json"
    approved_sha = store(approval_file, {"approved_sha256": "5" * 64})
    config = root / "config.json"
    selected = {"bindings": statics, "python": str(python), "entry": str(entry), "entry_sha256": "2" * 64,
                "native_runtime": str(runtime_root)}
    profiles = dict.fromkeys(("qwen-text", "ct2l-text", "dq-question"), selected)
    if cpu:
        profiles["ct2l-text"] = {**selected, "cpu": True}
    if profile == "f53-extraction":
        profiles[profile] = selected
    pin = store(config, {"packets": str(folder.parent), "bootstrap_sha256": "3" * 64,
                         "isolation": str(runtime_root / "isolation.py"), "isolation_sha256": "6" * 64,
                         "profiles": profiles,
                         "negative_paths": [str(root / "hidden")]})
    with pytest.raises(Denied, match="PGX_MOUNT_CONFIGURATION_DIVERGENT"):
        OperationMounts(config, "0" * 64, publisher_uid=os.geteuid(), packet_uid=os.geteuid())
    service = OperationMounts(config, pin, publisher_uid=os.geteuid(), packet_uid=os.geteuid())
    args = dict(session=session, profile=profile, expected=expected, plan=plan, native_approval_sha256=approved_sha)
    raw = service.materialize(**args)
    assert service.materialize(**args) == raw == (folder / "mount.json").read_bytes()
    view = decode(raw)
    assert view["operation_sha256"] == operation
    assert view["root"] == str(folder / "mount-root")
    assert view["output"] == str(folder / "execution")
    assert set(view["devices"]) == (set() if cpu else DEVICES)
    assert binding(folder / "dq56-control", kind="tree") in view["bindings"]
    assert not (folder / "dq56-control").exists()
    assert binding(folder, kind="tree") not in view["bindings"]
    if profile != "dq-question":
        assert view["arguments"] == ((["--worker"] if cpu else []) + [str(folder), str(runtime_root)]
                                     + (["--pgx-mounted-f53"] if profile == "f53-extraction" else []))
    if profile == "qwen-text":
        assert_protected_preflight(root, session, expected, plan, approved_sha, raw)
    if profile == "f53-extraction":
        assert binding(decoder) in view["bindings"]
        missing_readme = {**selected, "bindings": [row for row in statics if row["target"] != str(checkpoint / "README.md")]}
        incomplete = {**service.settings, "profiles": {**profiles, profile: missing_readme}}
        incomplete_config = root / "incomplete.json"
        incomplete_pin = store(incomplete_config, incomplete)
        incomplete_service = OperationMounts(incomplete_config, incomplete_pin, publisher_uid=os.geteuid(),
                                             packet_uid=os.geteuid())
        with pytest.raises(Denied, match="PGX_MOUNT_F53_PROFILE_DIVERGENT"):
            incomplete_service.build(**args)
        with pytest.raises(Denied, match="PGX_NATIVE_SESSION_DIVERGENT"):
            service.build(**{**args, "profile": "qwen-text"})
        wrong_plan = {**plan, "timeout_seconds": 240}
        store(folder / "pending.json", {"expected": expected, "plan": wrong_plan})
        with pytest.raises(Denied, match="PGX_MOUNT_F53_PROFILE_DIVERGENT"):
            service.build(**{**args, "plan": wrong_plan})
        store(folder / "pending.json", {"expected": expected, "plan": plan})
    if profile == "ct2l-text":
        assert {"source": str(physical), "target": str(logical), "type": "file"} in view["bindings"]
    if profile == "dq-question":
        assert binding(approval_file) not in view["bindings"]
        assert view["arguments"][:6] == [str(worker), "4" * 64, "--request", str(packet / "request.json"),
                                        "--authorization", str(folder / "dq56-control/authorization.json")]
        assert {Path(row["target"]).name for row in view["bindings"] if row["target"].endswith(".jpg")} == {
            f"I{index}.jpg" for index in range(1, 10)}
        if supervised_close:
            assert binding(entry.with_name("pgx_cuda_context_close.py")) in view["bindings"]
            wrong_plan = {**plan, "files": {**plan["files"], "dq_supervised_close": "0" * 64}}
            store(folder / "pending.json", {"expected": expected, "plan": wrong_plan})
            with pytest.raises(Denied, match="PGX_MOUNT_QUESTION_CLOSE_DIVERGENT"):
                service.build(**{**args, "plan": wrong_plan})
            store(folder / "pending.json", {"expected": expected, "plan": plan})
        store(packet / "media/I1.jpg", b"invalid")
        with pytest.raises(Denied, match="PGX_MOUNT_PACKET_DIVERGENT"):
            service.build(**args)
    store(approval_file, b"altered")
    with pytest.raises(Denied, match="PGX_MOUNT_PACKET_DIVERGENT"):
        service.build(**args)


SESSION = "694fa4d1-b02c-44d8-86c6-33e9b08feef4"
OPERATION = "7c78a79b-584a-4278-9d99-a05623f85597"


@pytest.mark.parametrize("profile,component,native_session", [
    ("qwen-text", "qwen", f"dq-iterative-{SESSION}"),
    ("ct2l-text", "crosstext2loc", f"dq-iterative-{SESSION}"),
    ("ct2l-text", "crosstext2loc", SESSION),
    ("dq-question", "dq_pilot", f"dq-dev-b-flexible-{OPERATION}"),
])
def test_native_session_is_tied_to_registry_and_profile(profile, component, native_session):
    expected = {"operation_id": OPERATION, "session_id": native_session, "component": component,
                "input": {"pgx_session_id": SESSION}}
    assert bound_native_session(profile, expected, SESSION) == native_session
    with pytest.raises(Denied, match="PGX_NATIVE_SESSION_DIVERGENT"):
        bound_native_session(profile, expected, OPERATION)
    with pytest.raises(Denied, match="PGX_NATIVE_SESSION_DIVERGENT"):
        bound_native_session(profile, {**expected, "component": "foreign"}, SESSION)


def test_madrid_clip_wheel_outside_checkout_requires_registered_environment(tmp_path, monkeypatch):
    from scripts import pgx_native_ct2l as ct, qualify_ordinary_ct2l_cpu as cpu

    wheel = tmp_path / "clip-wheel/clip-1.0-py3-none-any.whl"
    installation = tmp_path / "text-runtime-v1/installation.json"
    files = dict(profile=ct.MADRID_PROFILE, installation=installation, clip_wheel=wheel)
    for name in ("installation", "clip_wheel"):
        files[name].parent.mkdir()
        files[name].write_bytes(name.encode())
    pins = {k: sha256(v.read_bytes()).hexdigest() for k,v in files.items()}
    release = SimpleNamespace(bound_assets=ct.bound_assets, MADRID_PROFILE=ct.MADRID_PROFILE,
                              MADRID_ASSETS=pins, require=ct.require)
    monkeypatch.setattr(cpu, "ROOT", tmp_path/"release")
    target = cpu.ROOT / "clip-wheel" / wheel.name
    target.parent.mkdir(parents=True)

    def request(paths):
        return dict(assets={k: dict(path=str(v), sha256=pins[k]) for k,v in paths.items()})

    inp = request(files)
    with pytest.raises(FileNotFoundError):
        cpu.worker_assets(release, inp)
    target.write_bytes(wheel.read_bytes())
    assert cpu.worker_assets(release, inp) == dict(files, clip_wheel=target)
    assert inp == request(files)
    for changes in (dict(profile=tmp_path/"other"), dict(clip_wheel=tmp_path/wheel.name),
                    dict(installation=tmp_path/"elsewhere/installation.json")):
        with pytest.raises(ValueError):
            cpu.worker_assets(release, request({**files, **changes}))
    target.write_bytes(b"distinta")
    with pytest.raises(ValueError):
        cpu.worker_assets(release, inp)


def test_partial_catalogue_cannot_replace_the_original_worker_bindings(tmp_path):
    empty = {"runtime_profiles":{"ct2l-text":{"bindings":[]}}}
    original = {"operational_static_bindings":{"ct2l-text":[]}}
    with pytest.raises(ValueError, match="Madrid incompleta"):
        operation_profile_bindings("ct2l-text", original, empty, madrid_release=tmp_path)


def native_text_fixture(root, session, limit):
    from scripts import pgx_materialize_operation_mount as delivery

    text = {"state":{"query_id":session}, "turns":[], "request":{"arm":"common"}}
    op = dict(session_id=session, operation_id=str(uuid4()), stage="text", round=0,
              source="supervised", input_sha256=digest(text))
    python, entry = root/"python", root/"entry.py"
    model = root/"model"
    expected = dict(input=text, input_sha256=digest(text), component="qwen", session_id="dq-iterative-"+session,
                    stage="E0", ground_truth_used=False, operation_id=op["operation_id"], mode="real",
                    checkpoint=str(model))
    plan = dict(operation_sha256=digest(expected), independent_runtime=dict(python=str(python)), mode="real",
                cgroup_memory_max=32*2**30, timeout_seconds=240, maximum_launches=1, retries=0, image_id=None)
    folder = root/"packets"/digest(expected)
    store(folder/"pending.json", dict(expected=expected, plan=plan))
    config = root/"mounts.json"
    selected = dict(python=str(python), entry=str(entry), native_runtime=str(root), entry_sha256="b"*64,
                    bindings=[binding(p) for p in (entry, python, model/"model.safetensors.index.json")])
    pin = store(config, dict(packets=str(folder.parent), bootstrap_sha256="c"*64,
                            isolation=str(root/"isolation.py"), isolation_sha256="d"*64,
                            profiles=dict.fromkeys(delivery.PROFILE_NAMES, selected), negative_paths=[str(root/"deny")]))
    grant = dict(contract_version="atlas-dq53-operator-approval-v1", mode="real", expires_at=limit.isoformat(),
                 maximum_launches=1, approved=True, operation_sha256=digest(expected), plan_sha256=digest(plan))
    return op, expected, plan, grant, pin, folder


def test_deliver_operator_approval_and_recover_missing_mount(root, monkeypatch):
    from research.dq_pilot53_supervisor import check_authorization
    from scripts import pgx_materialize_operation_mount as delivery
    from src.tfg_phase0 import pgx_operational_registry as registry

    uid = os.geteuid()
    session = str(uuid4())
    stage = dict(id="qwen-e0", kind="qwen")
    limit = datetime.now(timezone.utc) + timedelta(minutes=15)
    op, _, plan, grant, pin, folder = native_text_fixture(root, session, limit)
    mounts = OperationMounts(root/"mounts.json", pin, publisher_uid=uid, packet_uid=uid)
    body = dict(slot=stage["id"], permission_sha256="a"*64, history_sha256=digest([]), envelope=op,
                profile="qwen-text", configuration_sha256=pin, authorization=grant)
    context = dict(session=session, permission="a"*64, deadline=limit, operations=root/"operations")
    inbox = root/"inbox"
    for path in (inbox, context["operations"]):
        path.mkdir()
        path.chmod(0o2750)
    order = dict(body, sha256=digest(body))
    source = inbox/"qwen-e0.mount.json"
    store(source, order)
    with pytest.raises(Denied, match="PUBLISHER"):
        delivery.receive_native_order(mounts, inbox, stage, **context)
    # Solo en esta prueba los dos directorios privados pertenecen al UID de pytest.
    mounts.publisher_uid = uid + 1
    original = delivery.bounded_file
    directory = registry.protected_directory
    monkeypatch.setattr(registry, "protected_directory", lambda path, owner: directory(path, uid))
    monkeypatch.setattr(delivery, "bounded_file",
                        lambda path, owner, **kw: original(path, uid if path == source else owner, **kw))
    for delta in (dict(authorization={**grant, "approved":False}), dict(authorization={**grant,"maximum_launches":True}),
                  dict(authorization={**grant, "expires_at":(limit + timedelta(seconds=1)).isoformat()}),
                  dict(permission_sha256="0"*64), dict(configuration_sha256="0"*64),
                  dict(slot="qwen-e1"), dict(envelope={**op, "input_sha256":"d"*64})):
        changed = {**body, **delta}
        store(source, dict(changed, sha256=digest(changed)))
        with pytest.raises(Denied):
            delivery.receive_native_order(mounts, inbox, stage, **context)
    assert not (folder/"authorization.operator.json").exists()
    store(source, order)
    destinations = [folder / name for name in ("execution", "mount-root", "dq56-control")]
    for path in destinations:
        path.mkdir(mode=0o700)
        with pytest.raises(Denied, match="PGX_MOUNT_PACKET_DIVERGENT"):
            delivery.receive_native_order(mounts, inbox, stage, **context)
        assert path.is_dir() and not (folder/"authorization.operator.json").exists()
        path.rmdir()
    with monkeypatch.context() as broken:
        def cut(**kwargs):
            raise InterruptedError
        broken.setattr(mounts, "materialize", cut)
        with pytest.raises(InterruptedError):
            delivery.receive_native_order(mounts, inbox, stage, **context)
    approval = folder/"authorization.operator.json"
    identity = approval.stat()
    check_authorization(plan, **decode(approval.read_bytes()), now=datetime.now(timezone.utc))
    assert not (folder/"mount.json").exists()
    raw = delivery.receive_native_order(mounts, inbox, stage, **context)
    assert raw == delivery.receive_native_order(mounts, inbox, stage, **context)
    assert not any(os.path.lexists(path) for path in destinations)
    # La reapertura no altera las salidas ya creadas por el supervisor.
    for path in destinations:
        path.mkdir(mode=0o700)
    (folder/"execution"/"result").write_bytes(b"evidence")
    assert delivery.receive_native_order(mounts, inbox, stage, **context) == raw
    assert (folder/"execution"/"result").read_bytes() == b"evidence"
    assert os.path.samestat(identity, approval.stat())
    (root/"operations"/("a"*64+".revoked")).touch()
    with pytest.raises(Denied, match="REVOKED"):
        delivery.receive_native_order(mounts, inbox, stage, **context)


@pytest.mark.parametrize("delegated", [False, True])
def test_native_session_issuer_waits_for_matching_operator_view(root, monkeypatch, delegated):
    _pgx_reviewed_trajectory_fixtures = import_module("fases.04_integracion_ia.Infraestructura.tests.test_pgx_reviewed_trajectory")
    candidate = _pgx_reviewed_trajectory_fixtures.candidate
    observer_delivery = _pgx_reviewed_trajectory_fixtures.observer_delivery
    from scripts import pgx_materialize_operation_mount as mounts, pgx_publish_reserved_operation as app
    from src.tfg_phase0.pgx_operational_registry import SessionIssuer

    doc, auth = candidate()
    observer, budget = observer_delivery(doc, auth)
    session, uid = doc["session_id"], os.geteuid()
    inbox, state = root/"inbox", root/"state"
    for folder in ("operations","bindings","grants","inbox","questions","state"):
        path = root / folder
        path.mkdir()
        path.chmod(0o700 if folder == "state" else 0o2750)
    store(inbox/"observer.manifest.json", observer)
    store(inbox/"observer.budget.json", budget)
    store(root/"permission",auth)
    store(root/"document",doc)
    config = {name:str(root/name) for name in ("document","permission","state","operations","bindings","packets")}
    config.update(approved_manifest=digest(doc), approved_permission=digest(auth),
                  custody_sha256=doc["fixed_inputs"]["custody_receipt"], packet_uid=uid+1)
    op, expected, plan, grant, pin, folder = native_text_fixture(root, session, datetime.fromisoformat(auth["expires_at"]))
    if delegated:
        doc["fixed_inputs"]["native_scope"] = digest(app.native_scope(doc, auth["authority_sha256"], pin))
        auth["manifest_sha256"] = digest(doc)
        store(root/"permission",auth)
        store(root/"document",doc)
        config.update(approved_manifest=digest(doc), approved_permission=digest(auth))
    spec = dict(config=config, contract="atlas-custodian-reviewed-session/v1", issuer_sha256=auth["authority_sha256"],
                inputs=str(inbox), observer=dict(sha256=observer["sha256"], grants=str(root/"grants"),
                envelopes=str(root/"questions")), review_client=dict(
                    state=str(root/"supervisor"), outbox=str(root/"out"), supervisor_uid=uid),
                native_mounts=dict(path=str(root/"mounts.json"), sha256=pin))
    body = dict(slot="qwen-e0", permission_sha256=digest(auth), history_sha256=digest([]), envelope=op,
                profile="qwen-text", configuration_sha256=pin, authorization=grant)
    source = inbox/"qwen-e0.native.json"
    store(source, {**body,"sha256":digest(body)})

    # El test comparte UID entre los dos roles. No cambia la protección del programa.
    factory, bounded = mounts.OperationMounts, app.bounded_file
    def local(config_path, pin, *, publisher_uid, packet_uid):
        assert packet_uid == uid+1 and publisher_uid == uid
        return factory(config_path, pin, publisher_uid=uid, packet_uid=uid)
    monkeypatch.setattr(mounts, "OperationMounts", local)
    monkeypatch.setattr(app, "bounded_file", lambda file, owner, **kw: bounded(file, uid, **kw))
    supply = SessionIssuer.supply
    def interrupt(_):
        raise InterruptedError
    monkeypatch.setattr(SessionIssuer, "supply", lambda self, publish: supply(self, publish, wait=interrupt))
    def step():
        with pytest.raises(InterruptedError):
            app.supply(spec, custodian_uid=uid, expected_sha256=digest(spec))
    checked = {k:v for k,v in body.items() if k != "authorization"}
    checked.update(native_operation_sha256=digest(expected), plan_sha256=digest(plan))
    store(source, dict(checked, sha256=digest(checked)))
    if not delegated:
        with pytest.raises(Denied, match="APPROVAL_DIVERGENT"):
            app.supply(spec, custodian_uid=uid, expected_sha256=digest(spec))
        assert not (inbox/"qwen-e0.mount.json").exists()
        store(source, {**body,"sha256":digest(body)})
    step()
    order = decode((inbox/"qwen-e0.mount.json").read_bytes())
    assert order == dict(body, sha256=digest(body))
    assert not list(state.glob("*.issued.json")) and not list((root/"bindings").iterdir())
    service = local(root/"mounts.json", pin, publisher_uid=uid, packet_uid=uid+1)
    _, approval, args = mounts.checked_native_order(order, doc["stage_order"][0],
        session=session, permission=digest(auth), deadline=datetime.fromisoformat(auth["expires_at"]),
        history_sha256=digest([]), mounts=service)
    store(folder/"authorization.operator.json", approval)
    raw = service.materialize(**args)
    store(folder/"mount.json", raw+b" ")
    with pytest.raises(Denied, match="MOUNT_DIVERGENT"):
        app.supply(spec, custodian_uid=uid, expected_sha256=digest(spec))
    assert not list(state.glob("*.reserved.json"))
    store(folder/"mount.json", raw)
    published = []
    real_publish = app.publish
    def publish(config, *, custodian_uid):
        assert config["packet_uid"] == uid+1
        published.append(real_publish(dict(config,packet_uid=uid),custodian_uid=custodian_uid))
    monkeypatch.setattr(app, "publish", publish)
    step()
    step()
    assert len(published) == 1 and published[0]["operation"] == op
    assert len(list(state.glob("*.reserved.json"))) == len(list((root/"bindings").iterdir())) == 1


def test_delegated_packet_custody_and_operator_reopen_before_grant(root, monkeypatch):
    candidate = import_module("fases.04_integracion_ia.Infraestructura.tests.test_pgx_reviewed_trajectory").candidate
    from scripts import pgx_materialize_operation_mount as delivery, pgx_publish_reserved_operation as app
    from scripts import prepare_pgx_text_scope as packets
    from src.tfg_phase0 import pgx_operational_registry as registry
    from src.tfg_phase0.pgx_derived_ledger import PROFILES

    document, permission = candidate()
    session, uid = document["session_id"], os.geteuid()
    op, expected, plan, _, pin, folder = native_text_fixture(root, session, datetime.fromisoformat(permission["expires_at"]))
    (folder/"pending.json").unlink()
    folder.rmdir()
    folder.parent.chmod(0o700)
    mounts = OperationMounts(root/"mounts.json", pin, publisher_uid=uid, packet_uid=uid)
    mounts.publisher_uid = uid + 1
    inbox = root/"inbox"
    for path in (inbox, root/"operations"):
        path.mkdir()
        path.chmod(0o2750)
    expected.update(text_independent_runtime={"python":"fixture"})
    plan.update(files={}, operation_sha256=digest(expected))
    assets = dict(qwen=dict(runtime=digest(expected["text_independent_runtime"]), checkpoint=expected["checkpoint"],
                            prefill=None, files=digest({})))
    document["fixed_inputs"].update(native_assets=digest(assets),
        native_scope=digest(app.native_scope(document, permission["authority_sha256"], pin)))
    permission.update(manifest_sha256=digest(document))
    auth = digest(permission)
    ledger = SimpleNamespace(document=document, approval=permission, profiles=PROFILES)
    request = dict(operation=op, authority_sha256=auth)
    runner = dict(runner_uid=uid, requests=root/"requests", sessions=root/"sessions", assets=assets)
    stage = document["stage_order"][0]
    store(root/"sessions"/(session+".json"), dict(status="awaiting_authorization", workers=[dict(approval_scope=request)]))
    monkeypatch.setattr(packets, "build_text_packet", lambda *a, **k:dict(expected=expected, plan=plan))
    def derive():
        app.derive_packet(stage, ledger, runner, {}, {}, mounts, inbox, [])
    with pytest.raises(registry.PendingEvidence):
        derive()
    capture = root/"requests"/(op["operation_id"]+".json")
    store(capture, dict(operation=op, authority_sha256=auth, payload={}))
    with pytest.raises(Denied):
        derive()
    assert not list(inbox.iterdir())
    store(capture, dict(operation=op, authority_sha256=auth, payload=expected["input"]))
    for _ in range(2):
        with pytest.raises(registry.PendingEvidence):
            derive()
    assert sorted(p.suffixes[-2] for p in inbox.iterdir()) == [".native",".packet"]
    original = registry.protected_directory
    monkeypatch.setattr(registry, "protected_directory", lambda path, owner:original(path, uid))
    original_read = delivery.bounded_file
    monkeypatch.setattr(delivery, "bounded_file", lambda path, owner, **kw:original_read(path, uid, **kw))
    context = dict(session=session, permission=auth, operations=root/"operations")
    for _ in range(2):
        delivery.receive_native_packet(mounts, inbox, stage, **context)
        derive()
    real = folder.parent/digest(expected)
    assert [p.name for p in real.iterdir()] == ["pending.json"]
    store(real/"pending.json", {})
    with pytest.raises(Denied):
        derive()
    with pytest.raises(Denied):
        delivery.receive_native_packet(mounts, inbox, stage, **context)
