from datetime import datetime, timedelta, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
from uuid import uuid4

import pytest

from scripts.inspect_codex_observer_quota import query_windows, read_windows
from src.tfg_phase0 import pgx_host_launch_policy as launch
from src.tfg_phase0.pgx_derived_ledger import DerivedLedger, GPU_FIELDS, PROFILES
from src.tfg_phase0.pgx_supervisor_dispatch import Denied, digest


PROPOSAL = Path(__file__).resolve().parents[1] / "config/development_centre_trajectory_scope_v2.json"
NOW = datetime(2026, 12, 2, 9, tzinfo=timezone.utc)


def sealed_fixture():
    document = json.loads(PROPOSAL.read_bytes())
    slots = {row["id"] for row in document["stage_order"]}
    fixed = {name: "1" * 64 for row in document["stage_order"] for name in row["requires"] if name not in slots}
    document.update(session_id=str(uuid4()), status="SEALED_FOR_APPROVAL", fixed_inputs=fixed)
    approval = {"session_id": document["session_id"], "manifest_sha256": digest(document), "approved": True,
                "authority_sha256": "2" * 64, "expires_at": (NOW + timedelta(hours=2)).isoformat()}
    return document, approval


def materialize(stage, history, fixed):
    profile, _, memory = PROFILES[stage["kind"]]
    return {"profile": profile, "input_sha256": digest({"parents": history, "fixed": fixed}), "plan_sha256": "3" * 64,
            **({key: digest({"field": key, "stage": stage["id"]}) for key in GPU_FIELDS} if memory is not None else {})}


def result(issued, reservation):
    evidence = {"status": "ADMITTED_AND_RELEASED", "output_sha256": "a" * 64, "validated_decision_sha256": "b" * 64,
                "native_terminal_sha256": "c" * 64, "release_sha256": "d" * 64}
    if issued["dispatch"] is None:
        return evidence, None
    dispatch = {"operation_sha256": issued["dispatch"]["approval"]["operation_sha256"], "status": "SUCCEEDED",
                "terminal_sha256": evidence["native_terminal_sha256"], "release_sha256": evidence["release_sha256"],
                "reservation_sha256": reservation["sha256"], "output_sha256": "e" * 64}
    return evidence, {**dispatch, "sha256": digest(dispatch)}


def ledger(state, *, build=materialize, verify=result):
    state.mkdir(mode=0o700, exist_ok=True)
    document, approval = sealed_fixture()
    return DerivedLedger(state, document, approval, approved_manifest=digest(document),
                         approved_permission=digest(approval), custody_sha256="1" * 64,
                         materialize=build, verify_result=verify)


def test_derived_ledger_keeps_18_slots_and_11_dispatches(tmp_path):
    issuer = ledger(tmp_path / "ledger")
    dispatches = []
    with pytest.raises(Denied, match="PGX_MISSING_PARENTS"):
        issuer.issue("ct2l-e0", now=NOW)
    for row in issuer.document["stage_order"]:
        slot = row["id"]
        operation = issuer.issue(slot, now=NOW)
        assert issuer.issue(slot, now=NOW) == operation
        reservation = issuer.reserve(slot, operation["sha256"], now=NOW)
        with pytest.raises(Denied, match="PGX_SLOT_ALREADY_RESERVED"):
            issuer.reserve(slot, operation["sha256"], now=NOW)
        dispatch = operation["dispatch"]
        if dispatch is not None:
            assert dispatch["approval"]["maximum_launches"] == 1
            assert dispatch["scope"]["session_id"] == issuer.document["session_id"]
            dispatches.append(dispatch["approval"]["operation_sha256"])
        receipt = issuer.settle(slot, reservation["sha256"])
        assert issuer.settle(slot, reservation["sha256"]) == receipt
    assert len(set(dispatches)) == 11


def test_derived_ledger_refuses_escape_and_unverified_terminal(tmp_path):
    issuer = ledger(tmp_path / "invalid", build=lambda *args: {**materialize(*args), "bind": "/home"})
    with pytest.raises(Denied, match="PGX_DERIVATION_INPUT_DIVERGENT"):
        issuer.issue("qwen-e0", now=NOW)
    issuer = ledger(tmp_path / "window")
    started = issuer.issue("qwen-e0", now=NOW)
    reserved = issuer.reserve("qwen-e0", started["sha256"], now=NOW)
    issuer.verify_result = lambda operation, reservation: (result(operation, reservation)[0], None)
    with pytest.raises(Denied, match="PGX_TERMINAL_DIVERGENT"):
        issuer.settle("qwen-e0", reserved["sha256"])
    issuer.verify_result = result
    issuer.settle("qwen-e0", reserved["sha256"])
    later = NOW + timedelta(seconds=5200)
    following = issuer.issue("ct2l-e0", now=later)
    with pytest.raises(Denied, match="PGX_TRAJECTORY_WINDOW_EXPIRED"):
        issuer.reserve("ct2l-e0", following["sha256"], now=later)


def test_launcher_compiles_only_registered_profile_and_exact_mount(tmp_path, monkeypatch):
    document, approval = sealed_fixture()
    session = document["session_id"]
    expected = {"operation_id": str(uuid4()), "session_id": session}
    native_key = digest(expected)
    packet = tmp_path / native_key
    (packet / "dq56-control").mkdir(parents=True, mode=0o700)
    bootstrap = tmp_path / "pgx_mount_worker.py"
    bootstrap.write_bytes(b"fixture")
    bootstrap_sha = sha256(bootstrap.read_bytes()).hexdigest()
    mount = {"operation_sha256": native_key, "bootstrap_sha256": bootstrap_sha, "bindings": []}
    (packet / "mount.json").write_text(json.dumps(mount))
    authorization = {"approved_sha256": "7" * 64}
    (packet / "authorization.operator.json").write_text(json.dumps(authorization))

    def prepare(*args):
        return {"profile": "qwen-text", "input_sha256": "5" * 64, "plan_sha256": "6" * 64,
                "native_operation_sha256": native_key,
                "native_approval_sha256": sha256((packet / "authorization.operator.json").read_bytes()).hexdigest(),
                "mount_sha256": sha256((packet / "mount.json").read_bytes()).hexdigest()}

    state = tmp_path / "launch-state"
    state.mkdir(mode=0o700)
    issuer = DerivedLedger(state, document, approval, approved_manifest=digest(document),
                           approved_permission=digest(approval), custody_sha256="1" * 64,
                           materialize=prepare, verify_result=result)
    issued = issuer.issue("qwen-e0", now=NOW)
    reserved = issuer.reserve("qwen-e0", issued["sha256"], now=NOW)
    monkeypatch.setattr(launch, "bounded_file", lambda path, uid, **kwargs: path.read_bytes())
    assert not launch.trusted_bootstrap(bootstrap, bootstrap_sha)
    monkeypatch.setattr(launch, "trusted_bootstrap",
                        lambda path, fingerprint: sha256(path.read_bytes()).hexdigest() == fingerprint)
    params = {"packet": packet, "permitted_mount": mount, "packet_uid": os.geteuid(), "bootstrap": bootstrap,
              "bootstrap_sha256": bootstrap_sha, "caller_namespaces": ("mnt:[1]", "user:[2]", "net:[3]", "ipc:[4]"),
              "native_expected": expected, "now": NOW,
              "lease_claim": {"operation_id": expected["operation_id"], "session_id": session,
                              "operation_sha256": native_key, "authorization_sha256": "7" * 64}}
    command = launch.launch_argv(issued, reserved, **params)
    assert command[0] == "/usr/bin/systemd-run" and "--property=RuntimeMaxSec=240" in command
    assert "--property=MemoryMax=34359738368" in command
    assert f"--unit=atlas-dq56-{expected['operation_id']}.service" in command
    with pytest.raises(Denied, match="PGX_LAUNCH_MOUNT_DIVERGENT"):
        launch.launch_argv(issued, reserved, **{**params, "permitted_mount": {**mount, "arguments": ["/usr/bin/sh"]}})
    with pytest.raises(Denied, match="PGX_LAUNCH_REQUEST_INVALID"):
        launch.launcher_request({"action": "launch", "session_id": session,
                                 "operation_sha256": native_key, "argv": ["/usr/bin/sh"]})


def test_quota_queries_account_only_and_redacts_response(tmp_path):
    code = '''
import json, sys
sequence = [json.loads(sys.stdin.readline())]
assert sequence[0]["method"] == "initialize"
print('{"id":0,"result":{}}', flush=True)
sequence.extend(json.loads(sys.stdin.readline()) for _ in range(2))
assert [item["method"] for item in sequence] == ["initialize","initialized","account/rateLimits/read"]
result = {"id": 1, "result": {"rateLimits": {"primary": {"usedPercent": 25, "windowDurationMins": 300,
          "resetsAt": 1796200000}, "secondary": None, "private": "skip this field"}}}
print(json.dumps(result), flush=True)
'''
    observed = query_windows((sys.executable, "-IB", "-c", code), environment={}, cwd=tmp_path)
    assert observed == {"codex/primary": {"used_percent": 25, "remaining_percent": 75,
                                        "window_minutes": 300, "resets_at_unix": 1796200000}}
    with pytest.raises(ValueError, match="Porcentaje"):
        read_windows({"rateLimits": {"primary": {"usedPercent": 101}}})
