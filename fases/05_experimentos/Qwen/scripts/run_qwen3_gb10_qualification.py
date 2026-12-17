"""Paquete de una carga Qwen3-8B bajo DQ56 y StageLease, sin inferencia."""

import argparse
from datetime import datetime, timedelta, timezone
from importlib.metadata import version
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from uuid import UUID, uuid4


WORKER = Path(__file__).resolve().parents[4] / "scripts" / "run_qwen3_gb10_load_worker.py"
FIXTURE_READER = Path(__file__).resolve().parents[4] / "scripts" / "probe_qwen3_safetensors_dropbehind.py"
TIMEOUT = 300
CGROUP = "--property=MemoryMax=32G"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("prepare", "run-authorized", "reconcile"))
    parser.add_argument("--runtime", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--checkpoint", type=Path)
    parser.add_argument("--authority")
    args = parser.parse_args()
    runtime = args.runtime.resolve(strict=True)
    sys.path.insert(0, str(runtime))
    from research import dq_pilot56_host as host, dq_pilot56_isolation as isolation
    from research.dq_pilot53_supervisor import POLICY_SHA256, VisualSupervisor, _owned
    from research.dq_pilot_stage_lease_v1 import LEASE_CODE, StageLease
    from scripts.dq_pilot32_e0_contract import MODEL, verify_snapshot
    from scripts.prepare_dq_pilot52_visual import digest, file_digest, native_bytes, publish, read, require

    root = args.output.resolve()
    lease = StageLease.for_host()
    require(Path(sys.prefix) == host.PYTHON.parent.parent and host.ROOT == runtime, "runtime DQ56 divergente")

    def assets(checkpoint):
        paths = {
            "launcher": Path(__file__), "worker": WORKER, "staging_reader": FIXTURE_READER,
            "host": host.HOST_CODE, "isolation": isolation.CODE, "lease": LEASE_CODE,
            "supervisor": runtime / "research/dq_pilot53_supervisor.py",
            "shard_lease": runtime / "scripts/dq_gb10_verified_shards.py",
            "snapshot_verifier": runtime / "scripts/qwen_snapshot_verification.py",
            "snapshot_contract": runtime / "scripts/dq_pilot32_e0_contract.py",
            "snapshot_reader": runtime / "scripts/run_dq_cpu_worker.py",
            "config": checkpoint / "config.json", "index": checkpoint / "model.safetensors.index.json",
        }
        from importlib.util import find_spec

        transformers = Path(find_spec("transformers").origin).parent
        paths["qwen3_modeling"] = transformers / "models/qwen3/modeling_qwen3.py"
        paths["qwen3_config"] = transformers / "models/qwen3/configuration_qwen3.py"
        return {purpose: file_digest(path.read_bytes()) for purpose, path in paths.items()}

    def build(expected, *, files, image_id):
        op = expected["operation_id"]
        require(image_id is None and str(UUID(op, version=4)) == op
                and expected == dict(mode="real", operation_id=op, session_id=f"qwen3-gb10-{op}",
                                     stage="load", component="qwen3_load_probe", ground_truth_used=False,
                                     checkpoint=expected["checkpoint"]), "operación Qwen CUDA divergente")
        return dict(contract_version="qwen3-gb10-dropbehind-load-v1", operation_sha256=digest(expected),
                    **expected, files=files, image_id=None, policy_sha256=POLICY_SHA256, model=MODEL,
                    timeout_seconds=TIMEOUT, maximum_launches=1, retries=0, max_forwards=0, max_generations=0,
                    transfer="safetensors-preadv-rwf-dontcache-pinned-bf16", cgroup_memory_max=32 * 1024**3,
                    packages={p: version(p) for p in ("torch", "transformers", "safetensors")})

    class Port(host.GB10HostPort):
        def verify_packet(self):
            expected = self.fetch_expected()
            verify_snapshot(self.checkpoint, full=False)
            require(self.plan == build(expected, files=assets(self.checkpoint), image_id=None)
                    and str(self.checkpoint) == self.plan["checkpoint"]
                    and read(root / "plan.json") == dict(plan=self.plan, plan_sha256=digest(self.plan)),
                    "plan, código o metadatos del checkpoint Qwen divergentes")

        def worker_args(self, gate, *extra):
            return isolation.launch(self.python, gate, WORKER, "--runtime", runtime, "--root", root,
                                    "--lease-root", lease.root, *extra)

        def preflight(self, plan):
            snapshot = super().preflight(plan)
            with TemporaryDirectory(prefix="qwen3-dq56-preflight-") as directory:
                gate = Path(directory) / "validate"
                gate.touch()
                proof = host.command(
                    "systemd-run", "--user", "--quiet", "--wait", "--pipe", "--collect",
                    "--expand-environment=no", "--property=RuntimeMaxSec=30", CGROUP, *isolation.PROPERTIES,
                    "--setenv=CUDA_VISIBLE_DEVICES=", "--", *self.worker_args(gate, "--validate-only"), timeout=35,
                )
            from json import loads
            row = loads(proof)
            require(row["status"] == "PASS_NO_CUDA" and row["plan_sha256"] == digest(plan)
                    and row["shards"] == 5 and row["tensors"] > 0, "preflight Qwen no conforme")
            return {**snapshot, "worker_validate_only": row}

        def start(self, plan):
            owner = read(lease.owner)
            self.verify_packet()
            require(plan == self.plan and owner["operation_sha256"] == plan["operation_sha256"]
                    and owner["operation_id"] == plan["operation_id"]
                    and host._unit(self.unit)["LoadState"] == "not-found"
                    and not host.ollama_models() and not host._cuda_pids() and host._other_pipeline_absent(),
                    "StageLease o ventana Qwen cambiaron antes del arranque")
            self.control.mkdir(mode=0o700)
            host.command(
                "systemd-run", "--user", "--quiet", "--service-type=exec", "--remain-after-exit",
                "--expand-environment=no", "--unit=" + self.unit, "--description=" + self.label,
                "--working-directory=" + str(runtime), "--property=KillMode=control-group",
                "--property=TimeoutStopSec=10s", "--property=Restart=no", "--property=UMask=0077",
                "--property=RuntimeMaxSec=" + str(TIMEOUT), CGROUP, *isolation.PROPERTIES,
                "--property=StandardInput=null", "--property=StandardError=inherit",
                "--property=StandardOutput=append:" + str(self.control / "worker.log"),
                "--property=UnsetEnvironment=PYTHONPATH PYTHONHOME HF_DEACTIVATE_ASYNC_LOAD CUDA_VISIBLE_DEVICES",
                *(f"--setenv={k}={v}" for k, v in host.ENV.items()), "--",
                *self.worker_args(self.control / "armed"),
            )
            row = host._unit(self.unit)
            identity = dict(unit=self.unit, invocation_id=row["InvocationID"], pid=int(row["MainPID"]),
                            cgroup_path=row["ControlGroup"], operation_sha256=plan["operation_sha256"])
            _owned(plan, identity)
            require(self._ours(identity)["ActiveState"] == "active"
                    and host._cgroup(identity["pid"]) == identity["cgroup_path"], "cgroup Qwen no acreditado")
            return identity

    class Supervisor(VisualSupervisor):
        build_plan = staticmethod(build)
        modes = ("real",)

        @staticmethod
        def _terminal(expected, verdict, observed, output):
            status, reason = verdict["status"], verdict["stop_reason"]
            proof_sha = None
            if status == "SUCCEEDED":
                try:
                    proof = read(output / "receipt.json")
                    sealed = read(root / "plan.json")
                    index = read(Path(expected["checkpoint"]) / "model.safetensors.index.json")
                    release = observed["dq_post_exit"]
                    require(observed["policy_compliant"] and release["cgroup_state"] == "removed"
                            and proof["identity"] == read(root / "dq56-control/armed")
                            and proof["identity"]["invocation_id"] == release["invocation_id"]
                            and proof["operation_sha256"] == digest(expected)
                            and proof["plan_sha256"] == sealed["plan_sha256"]
                            and proof["checkpoint_sha256"] == MODEL["artifact_manifest_sha256"]
                            and proof["status"] == "PASS" and proof["dtype"] == "bfloat16"
                            and proof["device"] == "cuda:0" and proof["cuda_allocated_after_release"] == 0
                            and proof["forwards"] == proof["generations"] == 0
                            and proof["tensors"] == len(index["weight_map"])
                            and proof["weights_bytes"] == index["metadata"]["total_size"]
                            and proof["phase_sha256"] == file_digest((output / "phases.jsonl").read_bytes()),
                            "recibo Qwen CUDA divergente")
                    proof_sha = file_digest((output / "receipt.json").read_bytes())
                except (KeyError, OSError, ValueError, TypeError):
                    status, reason = "FAILED", "postflight_or_load_receipt_unverified"
            return dict(contract_version="qwen3-gb10-qualification-terminal-v1", operation_id=expected["operation_id"],
                        operation_sha256=digest(expected), status=status, stop_reason=reason,
                        receipt_sha256=proof_sha, postflight_sha256=digest(observed),
                        release_verified=observed["resource_release_verified"])

    if args.action == "prepare":
        require(args.checkpoint is not None, "falta checkpoint original")
        checkpoint = args.checkpoint.absolute()
        verify_snapshot(checkpoint, full=False)
        op = str(uuid4())
        expected = dict(mode="real", operation_id=op, session_id=f"qwen3-gb10-{op}", stage="load",
                        component="qwen3_load_probe", ground_truth_used=False, checkpoint=str(checkpoint))
        plan = build(expected, files=assets(checkpoint), image_id=None)
        root.mkdir(mode=0o700)
        publish(root / "expected.json", native_bytes(expected))
        publish(root / "plan.json", native_bytes(dict(plan=plan, plan_sha256=digest(plan))))
        print(op, digest(plan))
        return

    expected = read(root / "expected.json")
    plan = read(root / "plan.json")["plan"]
    worker = Port(plan=plan, packet=root, checkpoint=Path(plan["checkpoint"]), control=root / "dq56-control",
                  output=root / "execution", fetch_expected=lambda: read(root / "expected.json"), lease=lease)
    supervisor = Supervisor(state=root / "state", inbox=root / "inbox", lease=lease, worker=worker)
    if args.action == "reconcile":
        terminal = supervisor.reconcile(expected, output=worker.output)
    else:
        require(args.authority and not (root / "authorization.json").exists(),
                "falta delegación explícita o ya se intentó esta operación")
        auth = dict(contract_version="atlas-dq53-operator-approval-v1", operation_sha256=digest(expected),
                    plan_sha256=digest(plan), expires_at=(datetime.now(timezone.utc) + timedelta(minutes=15)).isoformat(),
                    mode="real", maximum_launches=1, approved=True)
        publish(root / "delegation.json", native_bytes(dict(source=args.authority, operation_sha256=digest(expected),
                                                           plan_sha256=digest(plan), retries=0)))
        publish(root / "authorization.json", native_bytes(auth))
        terminal = supervisor.run(expected, plan, authorization=auth, approved_sha256=file_digest(native_bytes(auth)),
                                  output=worker.output)
    print(native_bytes(terminal).decode(), end="")
    return int(terminal["status"] != "SUCCEEDED")


if __name__ == "__main__":
    raise SystemExit(main())
