from datetime import datetime, timedelta, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import socket
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from uuid import uuid4

from src.tfg_phase0.pgx_derived_ledger import DerivedLedger
from src.tfg_phase0.pgx_operational_registry import OperationalRegistry, publish_reserved
from src.tfg_phase0.pgx_restricted_launcher import RestrictedLauncher, supervisor_peer
from src.tfg_phase0.pgx_supervisor_dispatch import Denied, digest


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
        self.expected = {"operation_id": str(uuid4()), "session_id": self.session}
        self.native = digest(self.expected)
        self.unit = f'atlas-dq56-{self.expected["operation_id"]}.service'
        self.packet = self.root / self.native
        (self.packet / "dq56-control").mkdir(parents=True, mode=0o700)
        self.bootstrap = self.root / "bootstrap.py"
        self.bootstrap.write_bytes(b"fixture")
        self.bootstrap_sha = sha256(self.bootstrap.read_bytes()).hexdigest()
        self.mount = {"operation_sha256": self.native, "bootstrap_sha256": self.bootstrap_sha, "bindings": []}
        (self.packet / "mount.json").write_text(json.dumps(self.mount))
        (self.packet / "authorization.operator.json").write_text(json.dumps({"approved_sha256": "7" * 64}))
        material = {"profile": "qwen-text", "input_sha256": "5" * 64, "plan_sha256": "6" * 64,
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
        self.envelope = {**self.expected, "stage": "text", "round": 0, "source": "supervised",
                         "input_sha256": material["input_sha256"]}

    def _directory(self, name, mode):
        path = self.root / name
        path.mkdir(mode=0o700)
        path.chmod(mode)
        return path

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

    def test_same_uid_outside_the_supervisor_cgroup_is_rejected(self):
        server, peer = socket.socketpair()
        with server, peer:
            self.assertFalse(supervisor_peer(server, "/system.slice/atlas-tfg-supervisor.service"))


if __name__ == "__main__":
    unittest.main()
