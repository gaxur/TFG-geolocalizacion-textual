#!/usr/bin/env python3
"""Califica CT2L CPU FP32 sobre el E0 ordinario admitido, bajo DQ56."""

import argparse
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
from threading import Event
from time import perf_counter
from uuid import uuid4


SOURCE = Path(__file__).resolve()
ROOT = SOURCE.parents[1]

if __name__ != "__main__":
    from scripts.pgx_native_ct2l import CPU_PROFILE as CPU_PROFILE, CPU_THREADS as CPU_THREADS


def build(ct2l, expected, *, files, image_id):
    inp = expected["input"]
    cpu_profile = ct2l.CPU_PROFILE
    cpu_hash = ct2l.digest(inp)
    ct2l.require(inp["profile"] == cpu_profile and expected["input_sha256"] == cpu_hash,
                 "Perfil CT2L CPU divergente")
    if expected.get("configuration_sha256") == ct2l.MADRID_ASSETS["profile"]:
        return ct2l.build(expected, files=files, image_id=image_id)
    gpu = {**inp, "profile": {key: value for key, value in cpu_profile.items() if key != "threads"}}
    gpu["profile"].update(device="NVIDIA GB10", cublas_allow_tf32=True)
    common = ct2l.build({**expected, "input": gpu, "input_sha256": ct2l.digest(gpu)}, files=files, image_id=image_id)
    return {**common, **expected, "contract_version": "atlas-pgx-ct2l-cpu-qualification/v1",
            "operation_sha256": ct2l.digest(expected)}


def worker_assets(ct2l, inp):
    """Proyecta el único destino de la rueda dentro de la entrega sin cambiar el plan autorizado."""
    assets = inp["assets"]
    wheel = Path(assets["clip_wheel"]["path"])
    if not wheel.is_relative_to(ROOT):
        installation = Path(assets["installation"]["path"])
        base = installation.parent.parent
        relative = Path("clip-wheel/clip-1.0-py3-none-any.whl")
        ct2l.require(Path(assets["profile"]["path"]) == ct2l.MADRID_PROFILE
                     and base.is_absolute() and base != base.parent and ".." not in base.parts
                     and installation == base / "text-runtime-v1/installation.json" and wheel == base / relative
                     and all(assets[name]["sha256"] == ct2l.MADRID_ASSETS[name]
                             for name in ("profile", "installation", "clip_wheel")),
                     "La rueda CLIP no pertenece al entorno de Madrid")
        alias = dict(assets["clip_wheel"], path=str(ROOT / relative))
        inp = dict(inp, assets=dict(assets, clip_wheel=alias))
    return ct2l.bound_assets(inp, verify_all=True)


def worker(folder, native):
    sys.path[:0] = [str(ROOT), str(native), "/atlas-ct2l-deps"]
    from src import tfg_phase0

    tfg_phase0.__path__.append(str(native / "src/tfg_phase0"))
    from scripts import pgx_native_ct2l as ct2l
    from src.tfg_phase0.expansion_profile import ExpansionProfile
    from src.tfg_phase0.f4_retrieval import exhaustive_rank, normalize_l2

    started = perf_counter()
    package = ct2l.read(folder / "pending.json")
    expected, plan = package["expected"], package["plan"]
    ct2l.require(native == ct2l.host.ROOT and plan == build(ct2l, expected, files=plan["files"], image_id=None),
                 "Paquete CT2L CPU divergente")
    approval = ct2l.read(folder / "authorization.operator.json")
    ct2l.visual.check_authorization(plan, approval["authorization"], approval["approved_sha256"],
                                    now=datetime.now(timezone.utc))
    control = folder / "dq56-control"
    armed, claim = (ct2l.read(control / name) for name in ("armed", "lease-claim.json"))
    operation = ct2l.digest(expected)
    group = ct2l.host._cgroup(os.getpid())
    cgroup = ct2l.host.CGROUPS / group.lstrip("/")
    ct2l.require(armed["operation_sha256"] == operation == claim["operation_sha256"]
                 and claim["authorization_sha256"] == approval["approved_sha256"]
                 and claim["operation_id"] == expected["operation_id"]
                 and armed["pid"] == os.getpid() and armed["cgroup_path"] == group
                 and (cgroup / "memory.max").read_text().strip() == str(ct2l.MEMORY_MAX)
                 and (cgroup / "memory.swap.max").read_text().strip() == "0"
                 and not ct2l.host.monitored_ollama(control / "monitor.jsonl", operation)
                 and not any(Path(node).exists() for node in ct2l.mounted.DEVICES),
                 "Worker CPU fuera de StageLease, cgroup o montaje")

    threads = ct2l.CPU_PROFILE["threads"]
    os.environ["CUDA_VISIBLE_DEVICES"] = ""
    os.environ["TORCHINDUCTOR_CACHE_DIR"] = "/tmp/atlas-torchinductor"
    os.environ["OMP_NUM_THREADS"] = str(threads)
    inp = expected["input"]
    files = worker_assets(ct2l, inp)
    torch, clip, facts = ct2l.qualified.runtime_profile(files, full=True)
    torch.set_num_threads(threads)
    torch.set_float32_matmul_precision("highest")
    profile = ExpansionProfile(ROOT, files["profile"], inp["assets"]["profile"]["sha256"])
    matrix, ids, cells, _, _ = ct2l.qualified.load_joint_gallery(
        profile.catalog.parent.parent, None, None, manifests=profile.manifests, deep_validate=False)
    ct2l.require(len(ids) == 1671 and tuple(ids) == profile.ids
                 and ct2l.digest(list(ids)) == inp["candidate_order_sha256"] and matrix.flags.c_contiguous
                 and sha256(memoryview(matrix).cast("B")).hexdigest() == inp["embedding_sha256"],
                 "Matriz o universo CT2L divergentes")
    tokens = clip.tokenize(inp["text"], context_length=300, truncate=True)
    ct2l.require(tokens.shape == (1, 300) and not torch.cuda.is_initialized(), "Contexto CPU divergente")
    runtime = ct2l.qualified.load_pinned_runtime(files["loader"])
    config = runtime.ModelConfig(files["checkpoint"], files["clip_weights"], files["cvg_utils"].parent,
                                 inp["assets"]["cvg_utils"]["sha256"], device="cpu", loader="direct_mmap_text")
    prepared = perf_counter()
    model, _, _ = runtime._load_checkpoint_direct(config, torch, clip, lambda phase: None)
    loaded = perf_counter()
    try:
        with torch.inference_mode():
            result = model.encode_text(tokens)
            ct2l.require(result.device.type == "cpu" and result.dtype == torch.float32, "Salida ajena a CPU FP32")
            vector = normalize_l2(result.numpy()[0], label="embedding textual")
            del result
    finally:
        del model
    encoded = perf_counter()
    ordered = exhaustive_rank(matrix, ids, vector, len(ids))
    rows = [{"candidate_id": key, "rank": rank, "cosine_similarity": score,
             "latitude": cells[key][0].latitude, "longitude": cells[key][0].longitude}
            for rank, (key, score) in enumerate(ordered, 1)]
    ranking = {"text_sha256": inp["text_sha256"], "rows": rows, "reserve": rows[:50], "top_k": rows[:10]}
    ct2l.require(not torch.cuda.is_initialized(), "La inferencia CPU inicializó CUDA")
    out = folder / "execution"
    ct2l.publish(out / "ranking.json", ct2l.native_bytes(ranking))
    ct2l.publish(out / "receipt.json", ct2l.native_bytes({
        "operation_sha256": operation, "identity": armed, "ranking_sha256": ct2l.digest(ranking),
        "device_profile": ct2l.CPU_PROFILE, "cuda_initialized": False, "cuda_build": facts["cuda_build"],
        "model_loads": 1, "forwards": 1, "wall_seconds": perf_counter() - started,
        "phase_seconds": {"preparation": prepared - started, "load": loaded - prepared,
                          "encode_and_release": encoded - loaded, "rank_and_persist": perf_counter() - encoded}}))


def launch(args):
    from scripts import resume_ordinary_after_ct2l_memory as resume
    from scripts.dq56_ordinary_driver_probe import write_once
    from scripts.prepare_ordinary_dq56_candidates import binding
    from src.tfg_phase0.pgx_supervisor_dispatch import bounded_file

    recovered = resume.recovered
    source = recovered.verify(args.source, args.source_sha256)
    resume.configure(source)
    from backend.atlas_api.dialogue_pgx_projection import ReleasedProjection
    from scripts import pgx_native_ct2l as ct2l
    from scripts.pgx_materialize_operation_mount import OperationMounts
    from src.tfg_phase0.expansion_profile import ExpansionProfile
    from research.dq_pilot_stage_lease_v1 import StageLease

    previous = Path(source["workspace"])
    lease = StageLease.for_host()
    sid = source["coordinator"]["session_id"]
    session_file = previous / "sessions" / (sid + ".json")
    session = resume.read(session_file)
    admitted, failed = session["workers"]
    ct2l.require(session["status"] == "stopped" and session["round"] == 0
                 and admitted["operation"]["stage"] == "text" and admitted["status"] == "SUCCEEDED"
                 and failed["operation"]["stage"] == "retrieval" and failed["status"] == "STOPPED_MEMORY"
                 and not (session["rankings"] or session["turns"]), "Checkpoint fuera de CT2L E0")
    _, text_decision, release = resume.release_record(previous, lease.root, admitted)
    failed_key, _, _ = resume.release_record(previous, lease.root, failed)
    prior = resume.read(previous / "qwen-e0.terminal.json")["terminal"]
    ct2l.require(prior["status"] == "ADMITTED_AND_RELEASED"
                 and prior["validated_decision_sha256"] == ct2l.digest(session["text_admissions"]["0"])
                 and prior["native_terminal_sha256"] == ct2l.digest(resume.read(Path(text_decision["path"]))["terminal"]),
                 "Falta la admisión E0")
    original = resume.read(previous / "packets" / failed_key / "pending.json")["expected"]
    old_input = ct2l.inputs(original)
    ct2l.require(old_input["text"] == session["queries"][0]["text"], "Consulta E0 divergente")
    inp = {**old_input, "profile": ct2l.CPU_PROFILE}
    expected = {**original, "input": inp, "input_sha256": ct2l.digest(inp), "operation_id": str(uuid4())}
    plan = build(ct2l, expected, files=ct2l.QUALIFIED_ASSETS, image_id=None)
    operation = plan["operation_sha256"]
    workspace = args.workspace
    ct2l.require(workspace.parent == previous.parent and not workspace.exists(), "Expediente CPU fuera de desarrollo")
    workspace.mkdir(mode=0o700)
    folder = workspace / "packets" / operation
    folder.parent.mkdir(mode=0o700)
    folder.mkdir(mode=0o700)
    archived = workspace / SOURCE.name
    with archived.open("xb") as stream:
        stream.write(SOURCE.read_bytes())
    mounts = recovered.read(source["mount_configuration"])
    mounts["packets"] = str(folder.parent)
    cfg = mounts["profiles"]["ct2l-text"]
    cfg.update(entry=str(SOURCE), entry_sha256=binding(archived)["sha256"])
    cfg["bindings"].append({"source": str(archived), "target": str(SOURCE), "type": "file"})
    config_path = workspace / "mounts.json"
    write_once(config_path, mounts)
    write_once(folder / "pending.json", {"expected": expected, "plan": plan})
    end = datetime.now(timezone.utc) + timedelta(minutes=10)
    approval = {"contract_version": "atlas-dq53-operator-approval-v1", "operation_sha256": operation,
                "plan_sha256": ct2l.digest(plan), "mode": "real", "approved": True,
                "maximum_launches": 1, "expires_at": end.isoformat()}
    seal = sha256(ct2l.native_bytes(approval)).hexdigest()
    authorization = folder / "authorization.operator.json"
    write_once(authorization, {"authorization": approval, "approved_sha256": seal})
    materializer = OperationMounts(config_path, binding(config_path)["sha256"], publisher_uid=os.geteuid(), packet_uid=os.geteuid())
    path, raw = materializer.build(session=sid, profile="ct2l-text", expected=expected, plan=plan,
                                   native_approval_sha256=binding(authorization)["sha256"])
    view = json.loads(raw)
    view["devices"] = []
    view["arguments"] = ["--worker", *view["arguments"]]
    ct2l.mounted.validate(view)
    write_once(path, view)
    fingerprint = binding(path)["sha256"]
    write_once(workspace / "scope.json", {"plan_sha256": ct2l.digest(plan), "mount_sha256": fingerprint,
               "source_scope": binding(args.source), "checkpoint": binding(session_file), "e0_release": release,
               "study_budget": binding(args.budget), "instruction": binding(args.instruction), "retries": 0,
               "qwen_launches": 0, "loads": 1, "forwards": 1, "implementation": binding(archived)})

    class Port(ct2l.Port):
        def __init__(self):
            files = ct2l.bound_assets(inp, verify_all=False)
            ct2l.ClosingHostPort.__init__(self, plan=plan, packet=folder, checkpoint=files["checkpoint"],
                control=folder / "dq56-control", output=folder / "execution", fetch_expected=lambda: expected,
                lease=lease, python=Path(source["ct2l_python"]))
            self.document, self.fingerprint = path, fingerprint
            self.cancelled, self.ct2l_guard = Event(), ct2l.CT2LMemoryGuard()

        def verify_packet(self):
            packet = ct2l.read(folder / "pending.json")
            ct2l.require(packet == {"expected": expected, "plan": plan}, "Paquete CT2L CPU sustituido")
            ct2l.bound_assets(inp, verify_all=False)

        def verify_view(self, current):
            actual = ct2l.mounted.load_plan(self.document, self.fingerprint)
            ct2l.require(actual == view and actual["operation_sha256"] == current["operation_sha256"]
                         and not actual["devices"], "Montaje fuera del perfil CT2L CPU")

    class Supervisor(ct2l.Supervisor):
        build_plan = staticmethod(lambda expected, **kwargs: build(ct2l, expected, **kwargs))

        @staticmethod
        def _terminal(expected, verdict, observed, output):
            status, rank_hash = verdict["status"], None
            if status == "SUCCEEDED":
                status = "FAILED"
                try:
                    ranking, receipt = (json.loads(bounded_file(output / name, os.geteuid(), limit=1024**2))
                                        for name in ("ranking.json", "receipt.json"))
                    profile = ExpansionProfile(ROOT, Path(source["ct2l_assets"]["profile"]["path"]),
                                               source["ct2l_assets"]["profile"]["sha256"])
                    ReleasedProjection(profile).retrieval({"query": {"text": inp["text"]}}, {"ranking": ranking})
                    ct2l.require(observed["policy_compliant"] and observed["resource_release_verified"]
                                 and observed["dq_post_exit"]["cgroup_state"] == "removed"
                                 and receipt["operation_sha256"] == operation
                                 and receipt["identity"] == ct2l.read(folder / "dq56-control/armed")
                                 and receipt["device_profile"] == ct2l.CPU_PROFILE and receipt["cuda_initialized"] is False
                                 and receipt["model_loads"] == receipt["forwards"] == 1
                                 and receipt["ranking_sha256"] == ct2l.digest(ranking), "Recibo CPU divergente")
                    status, rank_hash = "SUCCEEDED", receipt["ranking_sha256"]
                except (OSError, ValueError, TypeError, KeyError):
                    pass
            return {"contract_version": "atlas-pgx-ct2l-cpu-qualification-terminal/v1",
                    "operation_id": expected["operation_id"], "operation_sha256": operation, "status": status,
                    "ranking_sha256": rank_hash, "postflight_sha256": ct2l.digest(observed),
                    "release_verified": observed["resource_release_verified"]}

    if args.check:
        print("PREPARED", operation, flush=True)
        return 0
    port = Port()
    supervisor = Supervisor(state=workspace / "state", inbox=folder / "inbox", lease=lease, worker=port)
    with recovered.ComputeOccupancy() as occupancy, recovered.controlled_host(occupancy, end):
        ct2l.require(occupancy.count() == 0, "GB10 ocupada antes de calificar CPU")
        result = supervisor.run(expected, plan, authorization=approval, approved_sha256=seal, output=port.output)
    write_once(workspace / "result.json", result)
    print(json.dumps(result, sort_keys=True), flush=True)
    return int(result["status"] != "SUCCEEDED")


if __name__ == "__main__":
    if sys.argv[1:2] == ["--worker"]:
        worker(Path(sys.argv[2]).resolve(strict=True), Path(sys.argv[3]).resolve(strict=True))
    else:
        sys.path.insert(0, str(ROOT))
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument("source", type=lambda p: Path(p).resolve(strict=True))
        parser.add_argument("source_sha256")
        parser.add_argument("workspace", type=lambda p: Path(p).resolve())
        parser.add_argument("instruction", type=lambda p: Path(p).resolve(strict=True))
        parser.add_argument("budget", type=lambda p: Path(p).resolve(strict=True))
        parser.add_argument("--check", action="store_true")
        os.umask(0o077)
        raise SystemExit(launch(parser.parse_args()))
