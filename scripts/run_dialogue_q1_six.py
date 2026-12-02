"""Prepara o ejecuta una Q1 experimental sobre seis vistas selladas de H26."""

import argparse
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from pathlib import Path
import signal
import sys
from time import monotonic
from uuid import uuid4


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("prepare", "run"))
    for name in ("runtime", "control", "session", "study", "output", "lease"):
        parser.add_argument(f"--{name}", required=True, type=Path)
    parser.add_argument("--authority")
    args = parser.parse_args()
    if args.action == "run" and not args.authority:
        parser.error("La ejecución exige la referencia a la autorización delegada")
    runtime = args.runtime.resolve(strict=True)
    sys.path.insert(0, str(runtime))

    from research import dq_pilot56_host as host
    from research.dq_pilot_e1_multivisual import Q1_SIX, request_image_layout
    from research.dq_pilot_gb10_runtime_v1 import concise_request_messages, load_and_validate_request
    from research.dq_pilot53_supervisor import VisualSupervisor
    from research.dq_pilot_stage_lease_v1 import StageLease
    from scripts.check_dq_pilot53_processor import processor_check
    from scripts.prepare_dq_pilot52_visual import digest, file_digest, materialize_native, native_bytes, publish, read, require
    from scripts.prepare_dq_pilot53_worker import RUNTIME, prepare
    from scripts.run_dq_cpu_resident import MEMORY_MAX, MIN_AVAILABLE, VARIANT, plan_builder
    from scripts.run_dq_development_pair import DevelopmentPort, bound_assets
    from scripts.run_dq_flexible_concise import preflight, seal_expected

    require(runtime == host.ROOT and Path(sys.prefix) == host.PYTHON.parent.parent,
            "El ensayo debe usar el árbol aislado y el intérprete oficial")
    root = args.output.resolve()
    control = args.control.resolve(strict=True)
    source_study = args.study.resolve(strict=True)
    study = read(source_study / "processor-study.json")
    session_file = args.session.resolve(strict=True)
    original_session_sha = file_digest(session_file.read_bytes())
    require(original_session_sha == study["h26_sha256"], "H26 divergente del estudio previo")
    lease = StageLease.for_host(args.lease.resolve(strict=True))

    def assets(directory):
        return {**bound_assets(directory), "six_view_launcher": Path(__file__).resolve(),
                "six_view_protocol": source_study / "protocolo.json",
                "six_view_processor_study": source_study / "processor-study.json"}

    class Port(DevelopmentPort):
        last_pss_sample = 0.0

        def extra_assets(self):
            return assets(self.packet.parent)

        def _monitor_memory(self, identity, *, exited=False):
            sample, verdict = super()._monitor_memory(identity, exited=exited)
            now = monotonic()
            if not exited and now - self.last_pss_sample >= 5:
                self.last_pss_sample = now
                group = host.CGROUPS / identity["cgroup_path"].lstrip("/")
                try:
                    pids = (group / "cgroup.procs").read_text().split()
                    pss = sum(int(row.split()[1]) * 1024 for pid in pids
                              for row in Path(f"/proc/{pid}/smaps_rollup").read_text().splitlines()
                              if row.startswith("Pss:"))
                except (OSError, ValueError, IndexError):
                    pss = None
                with (self.control / "pss.jsonl").open("ab") as log:
                    log.write(native_bytes(dict(monotonic_ns=sample["monotonic_ns"], pss_bytes=pss)))
            return sample, verdict

    def case(directory, stage, *, lease):
        expected = read(directory / "expected.json")
        manifest = read(directory / "packet/plan.pending.json")
        plan = manifest["plan"]
        build = plan_builder(directory)
        require(expected["stage"] == stage == "E0" and plan["visual_profile"] == Q1_SIX
                and plan["experimental_visual_inputs"] == 6 and plan["timeout_seconds"] == 720
                and plan["maximum_launches"] == 1 and plan["retries"] == 0
                and plan == build(expected, files=plan["files"], image_id=None), "Plan experimental divergente")
        port = Port(plan=plan, packet=directory / "packet",
                    checkpoint=Path(read(directory / "packet/host-target.json")["checkpoint"]),
                    control=directory / "dq56-control", output=directory / "execution",
                    fetch_expected=lambda: read(directory / "expected.json"), lease=lease)
        return expected, manifest, build, port

    if args.action == "prepare":
        original_request, original_request_sha = load_and_validate_request(control / "packet/request.json")
        require(original_request_sha == study["control_request_sha256"], "Solicitud histórica divergente")
        source = read(control / "pending.json")["expected"]
        rank = read(control / "packet/ranking.json")
        reserve = read(control / "packet/reserve.json")
        panel = read(control / "packet/panel.json")
        h26 = read(session_file)["rankings"][0]
        require(source["input"]["request"] == original_request
                and source["input"]["ranking_sha256"] == digest(rank)
                and source["input"]["reserve_sha256"] == digest(reserve)
                and source["input"]["panel_sha256"] == digest(panel)
                and rank == h26["ranking"]["native_ranking"]
                and len(h26["reserve"]) == 50 and len(rank["results"]) == 253, "Linaje de E0 divergente")
        selected, sequences = [], set()
        for tier in (range(1, 4), range(4, 7), range(7, 11)):
            options = sorted((row for row in panel["images"] if int(row["candidate_ref"][1:]) in tier),
                             key=lambda row: (row["association"] != "camera_inside_candidate",
                                              row["surface_distance_m"], int(row["candidate_ref"][1:])))
            before = len(selected)
            for row in options:
                if row["sequence_id"] not in sequences:
                    selected.append(row["image_ref"])
                    sequences.add(row["sequence_id"])
                if len(selected) == before + 2:
                    break
            require(len(selected) == before + 2, "El tramo carece de dos vistas de secuencias distintas")
        panel.update(visual_profile=Q1_SIX, minimum_images=6, image_count=6)
        panel["images"] = [row for row in panel["images"] if row["image_ref"] in selected]
        missing = []
        for row in panel["candidates"]:
            if row["image_ref"] not in selected:
                missing.append(row["candidate_ref"])
                row.update(visual_status="unavailable", image_ref=None, association=None,
                           missing_reason="NO_ELIGIBLE_LOCAL_IMAGE")
        require([row["image_ref"] for row in panel["images"]] == study["image_refs"]
                and missing == study["missing_candidate_refs"], "Selección fuera de los criterios predeclarados")
        expected = deepcopy(source)
        operation_id = str(uuid4())
        session_id = f"dq-dev-b-flexible-{operation_id}"
        expected.update(operation_id=operation_id, session_id=session_id)
        inp = expected["input"]
        request = inp["request"]
        request.update(session_id=session_id, query_id=f"{operation_id}-E0", visual_profile=Q1_SIX,
                       missing_candidate_refs=missing, source_panel_sha256=digest(panel))
        request["images"] = [row for row in request["images"] if row["image_ref"] in selected]
        request["processor_expectation"]["image_order"] = [row["image_ref"] for row in request["images"]]
        require(request["images"] == study["provenance"] and len(request_image_layout(request)) == 6,
                "Las imágenes divergieron del estudio")
        messages = concise_request_messages(request)
        native_messages = messages.pop("messages")
        require(native_messages[0] == original_request["native_messages"][0]
                and native_messages[1]["content"][0] == original_request["native_messages"][1]["content"][0]
                and native_messages[1]["content"][-1] == original_request["native_messages"][1]["content"][-1],
                "Prompt histórico divergente")
        request.update(native_messages=native_messages, native_prompt_identity=messages)
        inp.update(panel_sha256=digest(panel),
                   panel_envelope_sha256=digest({"session_id": session_id, "panel": panel}),
                   candidates_and_photos_sha256=digest({"candidates": panel["candidates"], "images": panel["images"]}))
        seal_expected(expected)
        root.mkdir(mode=0o700)
        media = root / "input-media"
        media.mkdir(mode=0o700)
        for row in request["images"]:
            raw = (control / "packet" / row["logical_path"]).read_bytes()
            require(file_digest(raw) == row["sha256"], "Fotografía histórica divergente")
            publish(media / f"{row['sha256']}.jpg", raw)
        checkpoint = Path(read(control / "packet/host-target.json")["checkpoint"])
        path = materialize_native(expected, media=media, output=root / "measurement")
        report = processor_check(path, checkpoint, sha256=inp["request_sha256"], measure_layout=True)
        measured = report["expectation"]
        require(all(measured[key] == study["reduced"][key] for key in ("input_tokens", "pixel_values_shape"))
                and measured["image_grid_thw"] == study["reduced"]["grids"], "Procesador experimental divergente")
        request["processor_expectation"] = measured
        seal_expected(expected)
        for name, data in {
            "expected": expected, "cpu-policy": dict(timeout_seconds=720, memory_max=MEMORY_MAX,
                minimum_available=MIN_AVAILABLE, variant=VARIANT, keep_resident=False),
            "experiment": {"profile": Q1_SIX, "source_session_sha256": original_session_sha,
                "source_request_sha256": original_request_sha, "reserve_top50_sha256": digest(h26["reserve"]),
                "selected_views": [row["image_ref"] for row in request["images"]], "ground_truth_used": False},
        }.items():
            publish(root / f"{name}.json", native_bytes(data))
        context = dict(mode="real", stage="E0", session_id=session_id, ranking=rank, reserve=reserve,
                       **{key: inp[key] for key in ("ranking_sha256", "reserve_sha256", "ct2l_terminal_sha256",
                                                   "accumulated_description_sha256")})
        manifest = prepare(expected, context, panel, media=media, checkpoint=checkpoint, packet=root / "packet",
                           image_id=None, host_runtime=host.runtime_receipt(host.PYTHON, RUNTIME),
                           host_output=root / "execution", extra_assets=assets(root), plan_builder=plan_builder(root))
        print(manifest["plan_sha256"], flush=True)
        return

    expected, manifest, build, port = case(root, "E0", lease=lease)
    require(not (root / "authorization.json").exists(), "La delegación experimental ya fue emitida")
    proof = preflight(root, "E0", lease=lease, save=True, case_loader=case)
    require(proof["status"] == "PASS_NO_INFERENCE", "Preflight experimental no conforme")
    plan = manifest["plan"]
    authorization = dict(contract_version="atlas-dq53-operator-approval-v1", operation_sha256=digest(expected),
                         plan_sha256=digest(plan), expires_at=(datetime.now(timezone.utc) + timedelta(minutes=5)).isoformat(),
                         mode="real", maximum_launches=1, approved=True)
    publish(root / "authorization.delegation.json", native_bytes({
        "authority": args.authority, "preflight_sha256": file_digest((root / "preflight.cpu.json").read_bytes()),
        "maximum_launches": 1, "retries": 0,
    }))
    publish(root / "authorization.json", native_bytes(authorization))

    def cancel(_signum, _frame):
        if port.control.is_dir():
            (port.control / "cancel.requested").touch()

    signal.signal(signal.SIGTERM, cancel)
    signal.signal(signal.SIGINT, cancel)
    supervisor = VisualSupervisor(state=root / "state", inbox=root / "inbox", lease=lease, worker=port)
    supervisor.build_plan = build
    result = supervisor.run(expected, plan, output=port.output, authorization=authorization,
                            approved_sha256=file_digest(native_bytes(authorization)))
    require(file_digest(session_file.read_bytes()) == original_session_sha, "H26 cambió durante el ensayo")
    print(result["status"], flush=True)


if __name__ == "__main__":
    main()
