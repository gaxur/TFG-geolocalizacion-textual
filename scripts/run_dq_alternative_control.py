"""Despacho acotado de alternativas y entrega de estabilidad a StageLease."""

from datetime import datetime
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import sys

from scripts.run_dialoguevpr_cuda_recovered import ComputeOccupancy, controlled_host


def load_module(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def run(context):
    from backend.atlas_api.dialogue_passive_window import ContinuousStability

    read, bind, bound = (context[key] for key in ("read", "binding", "bound"))
    require, write_once, measured = (context[key] for key in ("require", "write_once", "measured"))
    workspace = context["WORK"]
    case = sys.argv[1]
    protocol = read(bound({"path": str(workspace / "protocol.json"), "sha256": sys.argv[3]}))
    require(sys.argv[2] == "1" and case in protocol["alternatives"]
            and protocol["maximum_launches"] == 2 and protocol["downloads"] == 0,
            "Despacho fuera del presupuesto")
    for asset in (protocol["question_runner"], protocol["observer_context"], *protocol["sources"]):
        bound(asset)
    stability = Path(sys.modules[ContinuousStability.__module__].__file__)
    require(bind(stability)["sha256"] == bind(workspace / stability.name)["sha256"],
            "El control de estabilidad no coincide con el protocolo")
    context["load_candidate_flexible"] = lambda: load_module("atlas_dq_alternative_flexible", workspace / "flexible.py")
    scope, overlay = context["configure"]()
    context["configured"] = (scope, overlay)
    custody = read(bound(scope["local_custody"]))
    from research import dq_pilot_stage_lease_v1 as lease_module
    from scripts.dq56_host_close import host

    root = Path(custody["lease"])
    lock = (root / "lease.lock").stat()
    require(root == (context["ROOT"] / ".runtime/stagelease").resolve(strict=True)
            and (lock.st_dev, lock.st_ino) == (custody["lock_device"], custody["lock_inode"]),
            "StageLease divergente del expediente de custodia")
    lease_module.host_lease_root = lambda: root
    lease = lease_module.StageLease.for_host()
    groups = set()
    for directory in (
        context["BASE"] / "hybrid-accreditation-completion-20261203" / case,
        context["BASE"] / "hybrid-accreditation-robustness-20261203" / case,
        context["BASE"] / "hybrid-accreditation-robustness-recovery-20261203" / case,
    ):
        for path in directory.glob("*/native-state/*/identity.json"):
            group = read(path)["cgroup_path"]
            resolved = (host.CGROUPS / group.lstrip("/")).resolve()
            require(resolved.is_relative_to(host.CGROUPS) and resolved.name.startswith("atlas-dq56-"),
                    "Cgroup ajeno al recinto de desarrollo")
            groups.add(resolved)

    def previous_groups():
        return {str(group): True for group in sorted(groups) if group.exists()}

    def dispatch(directory, packet, expected, plan, approval, approval_sha, supervisor, port,
                 lease, expires, stage, device, *, passive):
        require(passive and lease.root == root and host.ollama_models() == [],
                "El despacho exige la ventana y Ollama sin modelos")
        key = plan["operation_sha256"]
        release_path = root / f"{key}.release.json"
        original_preflight = port.preflight

        def preflight(requested):
            return monitor.preflight(
                lambda: original_preflight(requested), cancelled=port.cancelled, expires=expires,
                save=lambda record: write_once(directory / "stability-handoff.json", {
                    **record, "operation_sha256": key, "plan_sha256": context["blocks"].digest(plan),
                    "protocol_sha256": sys.argv[3],
                }),
            )

        port.preflight = preflight
        with controlled_host(occupancy, expires):
            write_once(packet / "dispatch-intent.json", {"operation_sha256": key, "protocol": sys.argv[3]})
            print(f"{case} {stage} · comprobación StageLease y DQ56", flush=True)
            with measured(directory / "dispatch.json", stage, device) as record:
                native = supervisor.run(expected, plan, authorization=approval, approved_sha256=approval_sha,
                                        output=port.output)
                if not release_path.is_file() and native["status"] != "SUCCEEDED":
                    native = supervisor.reconcile(expected, output=port.output)
                release = read(release_path)
                terminal_sha = context["blocks"].digest(native)
                require(release["terminal_sha256"] == terminal_sha and release["cgroup_state"] == "removed"
                        and not lease.owner.exists(), "Liberación divergente")
                record.update(verdict=native["status"], release=bind(release_path))
        write_once(directory / "native.json", native)
        return native, {"status": native["status"], "terminal_sha256": terminal_sha,
                        "release_sha256": bind(release_path)["sha256"]}

    with ComputeOccupancy() as occupancy, ContinuousStability(host, lease, occupancy,
                                                              previous_cgroups=previous_groups) as monitor:
        context["dispatch"] = dispatch
        context["main"](case)
