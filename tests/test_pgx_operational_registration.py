from datetime import datetime, timedelta, timezone
from hashlib import sha256
from itertools import product
import json
import os
from pathlib import Path
import socket
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from uuid import uuid4

from src.tfg_phase0.pgx_derived_ledger import DerivedLedger
from src.tfg_phase0.pgx_host_launch_policy import check_refinement_window, launch_argv
from src.tfg_phase0.pgx_native_control_candidate import RegisteredLaunch
from src.tfg_phase0.pgx_native_session import visual_operation_id
from src.tfg_phase0.pgx_operational_registry import OperationalRegistry, publish_reserved
from src.tfg_phase0.pgx_restricted_launcher import RestrictedLauncher, supervisor_peer
from src.tfg_phase0.pgx_supervisor_dispatch import Denied, digest
from src.tfg_phase0.pgx_trajectory_scope import REFINEMENT_CONTRACT, refinement_scope


ROOT = Path(__file__).resolve().parents[1]


class OperationalRegistrationTest(unittest.TestCase):
    def setUp(self):
        state = self.enterContext(TemporaryDirectory())
        self.root = Path(state).resolve()
        self.now = datetime.now(timezone.utc)
        document = json.loads((ROOT / "config/development_centre_trajectory_scope_v2.json").read_bytes())
        self.session = str(uuid4())
        slots = {stage["id"] for stage in document["stage_order"]}
        document.update(session_id=self.session, status="SEALED_FOR_APPROVAL",
                        fixed_inputs={name: "1" * 64 for stage in document["stage_order"]
                                      for name in stage["requires"] if name not in slots})
        approval = {"session_id": self.session, "manifest_sha256": digest(document), "approved": True,
                    "authority_sha256": "2" * 64, "expires_at": (self.now + timedelta(hours=2)).isoformat()}
        self.authority = digest(approval)
        self.expected = {"operation_id": str(uuid4()), "session_id": f"dq-iterative-{self.session}",
                         "component": "qwen", "mode": "real"}
        self.native = digest(self.expected)
        self.unit = f'atlas-dq56-{self.expected["operation_id"]}.service'
        self.packet = self.root / self.native
        (self.packet / "dq56-control").mkdir(parents=True, mode=0o700)
        self.bootstrap = self.root / "bootstrap.py"
        self.bootstrap.write_bytes(b"fixture")
        self.bootstrap_sha = sha256(self.bootstrap.read_bytes()).hexdigest()
        self.mount = {"operation_sha256": self.native, "bootstrap_sha256": self.bootstrap_sha,
                      "devices": ["/dev/nvidia-uvm", "/dev/nvidia0", "/dev/nvidiactl"], "bindings": []}
        (self.packet / "mount.json").write_text(json.dumps(self.mount))
        (self.packet / "authorization.operator.json").write_text(json.dumps({"approved_sha256": "7" * 64}))
        self.plan = {"operation_sha256": self.native}
        pending = self.packet / "pending.json"
        pending.write_text(json.dumps({"expected": self.expected, "plan": self.plan}))
        pending.chmod(0o600)
        material = {"profile": "qwen-text", "input_sha256": "5" * 64, "plan_sha256": digest(self.plan),
                    "native_operation_sha256": self.native}
        for field, name in (("native_approval_sha256", "authorization.operator.json"), ("mount_sha256", "mount.json")):
            path = self.packet / name
            path.chmod(0o600)
            material[field] = sha256(path.read_bytes()).hexdigest()
        self.ledger = DerivedLedger(self._directory("ledger", 0o700), document, approval,
                                    approved_manifest=digest(document), approved_permission=self.authority,
                                    custody_sha256="1" * 64, materialize=lambda *_: material, verify_result=None)
        self.issued = self.ledger.issue("qwen-e0", now=self.now)
        self.key = self.issued["dispatch"]["approval"]["operation_sha256"]
        self.envelope = {"operation_id": self.expected["operation_id"], "session_id": self.session,
                         "stage": "text", "round": 0, "source": "supervised", "input_sha256": material["input_sha256"]}

    def _directory(self, name, mode):
        path = self.root / name
        path.mkdir(mode=0o700)
        path.chmod(mode)
        return path

    def test_revocation_prevents_new_dispatch_but_preserves_reconciliation(self):
        from src.tfg_phase0.pgx_operational_registry import SessionIssuer
        operations, bindings = self._directory("ops", 0o2750), self._directory("tickets", 0o2750)
        issuer = SessionIssuer(self.ledger, operations, permission_sha256=self.authority, issuer_sha256="2"*64)

        def publish(slot, *_):
            return publish_reserved(self.ledger, slot, self.envelope, native_expected=self.expected,
                                    operations=operations, bindings=bindings)

        issuer.advance(publish)
        static = type("StaticRegistry", (), {"operations": {}})()
        registry = OperationalRegistry(static, operations, publisher_uid=os.geteuid(), authority_sha256=self.authority)
        request = {"session_id": self.session, "operation_sha256": self.key}
        registry.get({**request, "action": "preflight"})
        issuer.revoke("7"*64)
        issuer.revoke("7"*64)
        for action in ("submit", "preflight"):
            with self.assertRaisesRegex(Denied, "REVOKED"):
                registry.get({**request, "action": action})
        for action in ("cancel", "status", "recover"):
            self.assertEqual(registry.get({**request, "action": action}), self.issued["dispatch"])
        with self.assertRaisesRegex(Denied, "REVOKED"):
            issuer.advance(publish)
        with self.assertRaisesRegex(Denied, "REVOKED"):
            publish("qwen-e0")

    def test_revocation_while_waiting_does_not_repeat_dispatch(self):
        from src.tfg_phase0.pgx_operational_registry import SessionIssuer, PendingEvidence

        def pending(*args):
            raise PendingEvidence

        self.ledger.verify_result = pending
        issuer = SessionIssuer(self.ledger, self._directory("ops", 0o2750),
                               permission_sha256=self.authority, issuer_sha256="2"*64)
        dispatched = []
        with self.assertRaisesRegex(Denied, "REVOKED"):
            issuer.supply(lambda name, *_: dispatched.append(name), wait=lambda _: issuer.revoke("7"*64))
        self.assertEqual(dispatched, ["qwen-e0"])

    def test_reserved_scope_and_exact_envelope_are_required_for_publication(self):
        operations, bindings = self._directory("operations", 0o2750), self._directory("bindings", 0o2750)
        args = {"native_expected": self.expected, "operations": operations, "bindings": bindings}
        with self.assertRaisesRegex(Denied, "PGX_DERIVATION_RESERVATION_DIVERGENT"):
            publish_reserved(self.ledger, "qwen-e0", self.envelope, **args)
        self.ledger.reserve("qwen-e0", self.issued["sha256"], now=self.now)
        with self.assertRaisesRegex(Denied, "PGX_OPERATION_DIVERGENT"):
            publish_reserved(self.ledger, "qwen-e0", {**self.envelope, "operation_id": str(uuid4())}, **args)
        ticket = publish_reserved(self.ledger, "qwen-e0", self.envelope, **args)
        self.assertEqual(publish_reserved(self.ledger, "qwen-e0", self.envelope, **args), ticket)
        static = type("StaticRegistry", (), {"operations": {}})()
        registry = OperationalRegistry(static, operations, publisher_uid=os.geteuid(), authority_sha256=self.authority)
        request = {"action": "preflight", "session_id": self.session, "operation_sha256": self.key}
        self.assertEqual(registry.get(request), self.issued["dispatch"])
        self.assertEqual((bindings / f'{self.expected["operation_id"]}.json').stat().st_mode & 0o777, 0o640)
        with self.assertRaisesRegex(Denied, "PGX_INVALID_SCOPE"):
            registry.get({**request, "session_id": str(uuid4())})

    def test_launcher_consumes_before_dispatch_and_scopes_stop_to_the_invocation(self):
        reservation = self.ledger.reserve("qwen-e0", self.issued["sha256"], now=self.now)
        context = {"packet": self.packet, "permitted_mount": self.mount, "packet_uid": os.geteuid(),
                   "bootstrap": self.bootstrap, "bootstrap_sha256": self.bootstrap_sha,
                   "caller_namespaces": ("mnt:[1]", "user:[2]", "net:[3]", "ipc:[4]"),
                   "native_expected": self.expected, "now": self.now,
                   "lease_claim": {**self.expected, "operation_sha256": self.native, "authorization_sha256": "7" * 64}}
        state = self._directory("launcher", 0o700)
        commands, signals = [], []
        row = {"LoadState": "not-found", "MainPID": "42", "ExecMainPID": "42",
               "InvocationID": "a" * 32, "ControlGroup": f"/test/{self.unit}", "ActiveState": "active",
               "SubState": "running", "Result": "success", "ExecMainStatus": "0", "ExecMainCode": "1",
               "Description": f"Atlas DQ56 {self.native}"}

        def launch(command):
            self.assertTrue((state / f"{self.key}.launch.json").is_file())
            commands.append(command)
            row["LoadState"] = "loaded"

        launcher = RestrictedLauncher(state, resolve_launch=lambda *_: (self.issued, reservation, context),
                                      launch=launch, inspect=lambda _: row, signal=lambda *data: signals.append(data))
        request = {"action": "launch", "session_id": self.session, "operation_sha256": self.key}
        with patch("src.tfg_phase0.pgx_host_launch_policy.trusted_bootstrap", return_value=True):
            result = launcher.handle(request)
        self.assertEqual(result["status"], "STARTED")
        with self.assertRaisesRegex(Denied, "PGX_LAUNCH_CONSUMED"):
            launcher.handle(request)
        with self.assertRaisesRegex(Denied, "PGX_LAUNCH_SESSION_DIVERGENT"):
            launcher.handle({**request, "action": "stop", "session_id": str(uuid4())})
        row["InvocationID"] = "b" * 32
        with self.assertRaisesRegex(Denied, "PGX_LAUNCH_UNIT_DIVERGENT"):
            launcher.handle({**request, "action": "stop"})
        self.assertEqual(signals, [])
        row["InvocationID"] = "a" * 32
        self.assertEqual(launcher.handle({**request, "action": "stop"})["status"], "STOP_REQUESTED")
        self.assertEqual(signals, [(self.unit, result["identity"])])
        self.assertEqual(len(commands), 1)

    def test_broker_uses_protected_reservation_and_live_stagelease(self):
        operations, bindings = self._directory("operations", 0o2750), self._directory("bindings", 0o2750)
        lease_root = self._directory("lease", 0o700)
        reservation = self.ledger.reserve("qwen-e0", self.issued["sha256"], now=self.now)
        static = type("StaticRegistry", (), {"operations": {}})()
        registry = OperationalRegistry(static, operations, publisher_uid=os.geteuid(), authority_sha256=self.authority)
        args = {"native_expected": self.expected, "operations": operations, "bindings": bindings}
        probes = []
        resolver = RegisteredLaunch(registry, packets=self.root, packet_uid=os.geteuid(), lease_root=lease_root,
                                    bootstrap=self.bootstrap, bootstrap_sha256=self.bootstrap_sha,
                                    caller_namespaces=("mnt:[1]", "user:[2]", "net:[3]", "ipc:[4]"),
                                    probe=lambda *args: probes.append(args) or True)
        state = self._directory("launcher", 0o700)
        launcher = RestrictedLauncher(state, resolve_launch=resolver.launch, resolve_preflight=resolver.preflight,
                                      launch=None, inspect=lambda _: {"LoadState": "not-found"}, signal=None)
        request = {"action": "preflight", "session_id": self.session, "operation_sha256": self.key}
        mount = self.packet / "mount.json"
        with self.assertRaisesRegex(Denied, "PGX_LAUNCH_MOUNT_DIVERGENT"):
            publish_reserved(self.ledger, "qwen-e0", self.envelope, permitted_mount=b"{}", **args)
        publish_reserved(self.ledger, "qwen-e0", self.envelope, **args)
        with self.assertRaisesRegex(Denied, "PGX_DERIVATION_RESERVATION_UNPUBLISHED"):
            launcher.handle(request)
        raw_mount = mount.read_bytes()
        publish_reserved(self.ledger, "qwen-e0", self.envelope, permitted_mount=raw_mount, **args)
        self.assertEqual(launcher.handle(request), {"status": "PREFLIGHT_OK", "operation_sha256": self.key})
        self.assertEqual(probes[0][1:], (self.packet, self.expected, self.plan, self.mount))
        self.assertFalse(list(state.glob("*.launch.json")))
        mount.write_bytes(b"{}")
        with self.assertRaisesRegex(Denied, "PGX_LAUNCH_MOUNT_DIVERGENT"):
            launcher.handle(request)
        mount.write_bytes(raw_mount)
        with self.assertRaisesRegex(Denied, "PGX_LAUNCH_LEASE_DIVERGENT"):
            resolver.launch(self.session, self.key)

        lease = {**self.expected, "contract_version": "atlas-dq-exclusive-stage-lease-v1", "lease_id": str(uuid4()),
                 "operation_sha256": self.native, "authorization_sha256": "7" * 64}
        claim = lease_root / f"{self.native}.claim.json"
        owner = lease_root / "owner.json"
        recorded = self.packet / "dq56-control" / "lease-claim.json"
        for path in (claim, owner, recorded):
            path.write_text(json.dumps(lease))
            path.chmod(0o600)
        with self.assertRaisesRegex(Denied, "PGX_LAUNCH_LEASE_DIVERGENT"):
            resolver.launch(self.session, self.key)
        owner.unlink()
        os.link(claim, owner)
        issued, reserved, context = resolver.launch(self.session, self.key)
        self.assertEqual((issued, reserved), (self.issued, reservation))
        self.assertEqual(context["lease_claim"], lease)
        self.assertEqual(context["permitted_mount"], self.mount)
        with patch("src.tfg_phase0.pgx_host_launch_policy.trusted_bootstrap", return_value=True):
            command = launch_argv(issued, reserved, **context)
        self.assertIn(f"--unit={self.unit}", command)
        self.assertEqual(command[command.index("-p") + 1], "atlas-tfg-cuda-v1")
        owner.unlink()
        with self.assertRaisesRegex(Denied, "PGX_LAUNCH_LEASE_DIVERGENT"):
            resolver.launch(self.session, self.key)

    def test_same_uid_outside_the_supervisor_cgroup_is_rejected(self):
        server, peer = socket.socketpair()
        with server, peer:
            self.assertFalse(supervisor_peer(server, "/system.slice/atlas-tfg-supervisor.service"))

    def test_refinement_registers_one_signed_native_plan_per_profile(self):
        operations = self._directory("refinement-operations", 0o2750)
        bindings = self._directory("refinement-bindings", 0o2750)
        static = type("StaticRegistry", (), {"operations": {}})()
        registry = OperationalRegistry(static, operations, publisher_uid=os.geteuid(), authority_sha256=self.authority,
                                       refinement_profiles=["f53-extraction", "vlm-batch"])
        authorities = set()
        refinements = [("interrupted-e2", self.session, "f53", "f53-extraction", "osm", "qwen", 2)]
        for dialogue, osm, vlm in product((False, True), repeat=3):
            variant = f"D{int(dialogue)}-O{int(osm)}-V{int(vlm)}"
            session = str(uuid4())
            index = 3 if dialogue else 0
            if osm:
                refinements.append((variant, session, "f53", "f53-extraction", "osm", "qwen", index))
            if vlm:
                refinements.append((variant, session, "vlm", "vlm-batch", "vlm", "qwen3_vl_final", index))
        for variant, session, kind, profile, stage, component, index in refinements:
            with self.subTest(variant=variant, profile=profile, index=index):
                slot = f"{kind}-e{index}"
                inputs = {"handoff_sha256": digest({"session": session, "round": index})}
                input_sha256 = digest({"handoff": inputs["handoff_sha256"], "stage": stage})
                if kind == "vlm":
                    inputs.update(operation_input_sha256=input_sha256, batch_sha256=digest({"fixture": variant}),
                                  parent_operation_id=str(uuid4()))
                local_id = str(uuid4()) if kind == "f53" else visual_operation_id(inputs["batch_sha256"])
                expected = {"operation_id": local_id, "session_id": f"dq-iterative-{session}",
                            "component": component, "mode": "real", "stage": f"E{index}", "input": inputs,
                            "input_sha256": digest(inputs)}
                if kind == "f53":
                    expected.update(f53_independent_runtime={}, f53_static_cache={})
                native_key = digest(expected)
                plan = {"operation_sha256": native_key, "image_id": None}
                envelope = {"operation_id": local_id, "session_id": session, "stage": stage, "round": index,
                            "source": "supervised", "input_sha256": input_sha256}
                publication_request = {"contract": "atlas-pgx-protected-dispatch-request/v1", "operation": envelope,
                                       "native_binding": {"operation_sha256": native_key, "plan_sha256": digest(plan)},
                                       "handoff_sha256": inputs["handoff_sha256"]}
                pending = {"expected": expected, "plan": plan}
                with self.assertRaisesRegex(Denied, "PGX_REFINEMENT_INPUT_DIVERGENT"):
                    refinement_scope({**publication_request, "handoff_sha256": "d" * 64}, pending,
                                     custody_receipt_sha256="1" * 64)
                document = refinement_scope(publication_request, pending, custody_receipt_sha256="1" * 64)
                self.assertEqual(document["contract"], REFINEMENT_CONTRACT)
                self.assertEqual(document["stage_order"][0]["id"], slot)
                fixed = document["fixed_inputs"]
                approval = {"session_id": session, "manifest_sha256": digest(document), "approved": True,
                            "authority_sha256": "2" * 64, "expires_at": (self.now + timedelta(minutes=15)).isoformat()}
                authority = digest(approval)
                authorities.add(authority)
                mount = {"operation_sha256": native_key}
                raw_mount = json.dumps(mount).encode()
                material = {"profile": profile, "input_sha256": fixed["stage_input"], "plan_sha256": fixed["native_plan"],
                            "native_operation_sha256": native_key, "native_approval_sha256": "3" * 64,
                            "mount_sha256": sha256(raw_mount).hexdigest()}
                ledger = DerivedLedger(self._directory(f"{variant}-{slot}-ledger", 0o700), document, approval,
                                       approved_manifest=digest(document), approved_permission=authority,
                                       custody_sha256=fixed["custody_receipt"],
                                       materialize=lambda *_: {**material, "plan_sha256": "5" * 64}, verify_result=None)
                with self.assertRaisesRegex(Denied, "PGX_REFINEMENT_INPUT_DIVERGENT"):
                    ledger.issue(slot, now=self.now)
                ledger.materialize = lambda *_: material
                issued = ledger.issue(slot, now=self.now)
                reservation = ledger.reserve(slot, issued["sha256"], now=self.now)
                check_refinement_window(issued, reservation, now=self.now + timedelta(seconds=120))
                with self.assertRaisesRegex(Denied, "PGX_TRAJECTORY_WINDOW_EXPIRED"):
                    check_refinement_window(issued, reservation, now=self.now + timedelta(seconds=121))
                with self.assertRaisesRegex(Denied, "PGX_SLOT_ALREADY_RESERVED"):
                    ledger.reserve(slot, issued["sha256"], now=self.now)
                self.assertEqual(reservation["issued_sha256"], issued["sha256"])
                with self.assertRaisesRegex(Denied, "PGX_REFINEMENT_RESERVATION_REQUIRED"):
                    publish_reserved(ledger, slot, envelope, native_expected=expected,
                                     operations=operations, bindings=bindings)
                ticket = publish_reserved(ledger, slot, envelope, native_expected=expected,
                                          operations=operations, bindings=bindings, permitted_mount=raw_mount)
                self.assertEqual(ticket["native_binding"], {"operation_sha256": native_key, "plan_sha256": digest(plan)})
                request = {"action": "preflight", "session_id": session, "operation_sha256": ticket["operation_sha256"]}
                self.assertEqual(registry.get(request), issued["dispatch"])
                self.assertEqual(registry.reserved_launch(request), (issued, reservation, mount))
                with self.assertRaisesRegex(Denied, "PGX_INVALID_SCOPE"):
                    registry.get({**request, "session_id": str(uuid4())})
                unavailable = OperationalRegistry(static, operations, publisher_uid=os.geteuid(), authority_sha256=authority)
                with self.assertRaisesRegex(Denied, "PGX_PROFILE_DISABLED"):
                    unavailable.get(request)
        self.assertEqual(len(authorities), 9)


if __name__ == "__main__":
    unittest.main()
