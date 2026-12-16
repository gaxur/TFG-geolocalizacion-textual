"""Preparación y cotejo de CT2L E1 de desarrollo. Sin despacho ni permisos."""
from hashlib import sha256
import json
from math import isfinite

from scripts import development_ct2l_peak as peak
from src.tfg_phase0.pgx_supervisor_dispatch import valid_sha
from scripts.development_terminal_replay import release_of, require, worker
from src.tfg_phase0.dialogue_text_blocks import digest, text_digest


def prepare_stopped_e1(raw_state, raw_release, original, request, prefix, proposal, *, profile):
    """Reconstruye en memoria una única entrada CT2L E1 desde un veto liberado.

    El llamante coteja solicitud, prefijo y propuesta por sus huellas externas
    y proporciona el perfil textual original en un intérprete aislado. Las
    cargas de API y nativa tienen hashes distintos. Ninguna permite despachar.
    """
    from pathlib import Path
    from uuid import UUID

    from backend.atlas_api.dialogue_catalogs import ExpansionSessions
    from backend.atlas_api.dialogue_native import NativeWorkers
    from backend.atlas_api.dialogue_workers import SequentialWorkers
    from scripts import pgx_native_ct2l as ct
    from src.tfg_phase0.development_trajectory_receipts import stopped_boundary
    from src.tfg_phase0.pgx_native_session import bound_native_session

    require(sha256(raw_state).hexdigest() == request["original_session_sha256"]
            == proposal["source_session_sha256"] == prefix["prefix_sha256"]
            and request["stage"] == prefix["stage"] == "E1" and request["component"] == "crosstext2loc"
            and request["ground_truth_used"] is prefix["ground_truth_used"] is False
            and request["projection_allowed"] is proposal["projection_allowed"] is False
            and request["dispatch_allowed"] is proposal["dispatch_allowed"] is False
            and request["new_permission_required"] is True, "alcance de E1")
    state = json.loads(raw_state)
    sid = state["id"]
    parent = request["stopped_parent"]
    veto = worker(state, "retrieval", 1, "STOPPED_MEMORY")
    native = veto["terminal"]["telemetry"]["supervisor_terminal"]
    release = release_of(native, raw_release, parent["release"], "crosstext2loc")
    stop = proposal["stopped"]
    boundary = stopped_boundary(state, release, archive_sha256=stop["archive_digest"],
                                release_sha256=stop["release_digest"])
    require(boundary == stop and sid == proposal["session_id"] and state["source"] == "supervised"
            and state["interactive_modules"] == {"dialogue": True, "osm": False, "vlm": False}
            and state["round"] == 1 and len(state["workers"]) == 6 and state["workers"][-1] == veto
            and len(state["panels"]) == 1 and digest(state["panels"][0]) == prefix["panel_e0"]
            and digest(native) == parent["terminal"] and prefix["ranking_e1"] is None
            and parent["operation"] == proposal["original_operation"] == boundary["consumed"]
            and parent == prefix["physical_receipts"][-1], "veto consumido")
    history = [{key: state["turns"][0][key] for key in ("question", "answer", "clarifications")}]
    require(digest(history) == prefix["history"] == request["history"]
            and digest(state["text_state"]) == prefix["state"] == request["state"]
            and digest(worker(state, "question", 0)["terminal"]) == prefix["question"]
            and worker(state, "text", 1)["terminal"]["telemetry"]["supervisor_terminal"]["status"] == "SUCCEEDED",
            "conversación y Qwen")
    old_rank = state["rankings"][0]
    full = old_rank["ranking"]["native_ranking"]
    require(profile.seal == prefix["configuration"] == request["configuration"]
            and state["search_area"]["catalog_identity"] == profile.area["catalog_identity"]
            and old_rank["ranking"] == worker(state, "retrieval", 0)["terminal"]["result"]
            and digest(full["ranking"]) == prefix["ranking_e0"] and len(full["ranking"]) == 1671
            and digest(full["reserve_top50"]) == prefix["reserve_e0"]
            and full["reserve_top50"] == [r["candidate_id"] for r in old_rank["reserve"]]
            and state["reserve_size"] == len(old_rank["reserve"]) == 50, "reserva E0")
    workers = SequentialWorkers("supervised", {}, None)
    store = ExpansionSessions(Path("sessions"), workers, state["search_area"],
                              experimental_root=Path("experiments"), read_only=True)
    payload = store.retrieval_payload(state)
    query = payload["query"]
    require(digest(payload) == veto["operation"]["input_sha256"] and query == state["queries"][1]
            and query["status"] == "READY_FOR_CT2L" and query["round"] == 1
            and request["clip"] == prefix["queries"][1] == dict(
                clip=query["effective_token_ids_sha256"], text=text_digest(query["text"]),
                positions=query["accumulated"]["positions"], context=query["context_positions"],
                status=query["status"])
            and query["effective_token_ids_sha256"] != state["queries"][0]["effective_token_ids_sha256"],
            "entrada API y CLIP")
    previous = original["expected"]
    require(digest(previous) == parent["operation"] and previous["operation_id"] == veto["operation"]["operation_id"]
            and previous["session_id"] == sid and previous["stage"] == "E1"
            and original["plan"] == ct.build(previous, files=ct.QUALIFIED_ASSETS, image_id=None),
            "operación de origen")
    new_id = proposal["new_operation_id"]
    require(str(UUID(new_id)) == new_id and UUID(new_id).version == 4
            and all(row["operation"]["operation_id"] != new_id for row in state["workers"]), "identidad sucesora")
    operation = dict(veto["operation"], operation_id=new_id)
    inputs = dict(profile=ct.CPU_PROFILE, text=query["text"], text_sha256=text_digest(query["text"]),
                  assets=previous["input"]["assets"], candidate_order_sha256=digest(list(profile.ids)),
                  embedding_sha256=prefix["input_bindings"]["embedding_sha256"])
    for key in ("description_sha256", "qwen_terminal_sha256", "interpretation_sha256", "text_admission_sha256"):
        inputs[key] = payload[key]
    require({k: v for k, v in inputs.items() if k.endswith("_sha256")} == request["inputs"] == prefix["input_bindings"]
            and proposal["profile"] == ct.CPU_PROFILE and prefix["asset_bindings"] == proposal["qualified_assets"]
            == ct.QUALIFIED_ASSETS and digest(inputs) == proposal["input_sha256"], "entrada nativa")
    model = previous["model"]
    expected = NativeWorkers.expected(operation, "crosstext2loc", model, model["cvg_commit"],
                                      profile.seal, ct.visual.POLICY_SHA256, inputs, session_id=sid)
    bound_native_session("ct2l-text", expected, sid)
    plan = ct.build(expected, files=ct.QUALIFIED_ASSETS, image_id=None)
    require(expected == dict(previous, operation_id=new_id)
            and digest(expected) == proposal["native_operation_sha256"] != parent["operation"]
            and digest(plan) == proposal["native_plan_sha256"]
            and plan["maximum_launches"] == proposal["max_invocations"] == 1
            and plan["retries"] == proposal["retries"] == plan["memory_swap_max_bytes"] == 0
            and plan["timeout_seconds"] == proposal["watchdog_s"] == 240
            and plan["cgroup_memory_max"] == proposal["memory_max_bytes"] == 24 * 2**30, "plan sucesor")
    return dict(operation=operation, payload=payload, expected=expected, plan=plan, parent=parent,
                dispatch_allowed=False, projection_allowed=False, resume_allowed=False)


def pressure_summary(rows, *, local):
    """Extremos y deltas observados. Una disminución impide comparar contadores."""
    def delta(values):
        require(all(type(v) is int and v >= 0 for v in values)
                and all(a <= b for a, b in zip(values, values[1:])), "reinicio de contador")
        return values[-1] - values[0]

    require(len(rows) >= 2, "cobertura de presión")
    stream = [r["cgroup_memory"] for r in rows] if local else rows
    pressure = [r["pressure" if local else "host_memory_pressure"] for r in stream]
    psi = {}
    for kind in ("some", "full"):
        values = [r[kind] for r in pressure]
        require(all(type(v["avg10"]) in (int, float) and 0 <= v["avg10"] <= 100 for v in values), "PSI")
        total = [v["total_us"] for v in values]
        psi[kind] = dict(max_avg10=max(v["avg10"] for v in values), start_us=total[0],
                         end_us=total[-1], delta_us=delta(total))
    counts = [r["stat" if local else "vmstat"] for r in stream]
    fields = ("pgscan_direct", "pgsteal_direct", "pswpin", "pswpout")
    if local:
        fields += ("pgscan", "pgsteal")
    return dict(psi=psi, delta_pages={k: delta([r[k] for r in counts]) for k in fields})


def inspect_e1(packet, state_dir, release_raw, *, operation_sha256, plan_sha256, release_sha256,
               ranking_sha256, profile, peak_sha256=None):
    """Coteja evidencias ya cerradas. Sin sello de pico solo devuelve el diagnóstico.

    Los sellos de entrada deben llegar por la vía independiente. El SHA-256 de
    liberación corresponde al fichero y el del pico al JSON canónico.
    """
    from backend.atlas_api.dialogue_pgx_projection import ReleasedProjection, CT2L_CPU_PROFILE
    from scripts import pgx_native_ct2l as ct

    def read(path):
        return json.loads(path.read_bytes())

    package = read(packet / "pending.json")
    expected, plan = package["expected"], package["plan"]
    op = digest(expected)
    inputs = expected["input"]
    require(expected["stage"] == "E1" and op == operation_sha256 and digest(plan) == plan_sha256
            and expected["configuration_sha256"] == profile.seal
            and len(profile.ids) == 1671 and inputs["candidate_order_sha256"] == digest(list(profile.ids))
            and inputs["profile"] == ct.CPU_PROFILE
            and plan == ct.build(expected, files=ct.QUALIFIED_ASSETS, image_id=None), "operación E1")
    intent = read(state_dir / "intent.json")
    pre = intent["preflight"]
    decision = read(state_dir / "decision.json")
    terminal, post = decision["terminal"], decision["postflight"]
    release = release_of(terminal, release_raw, release_sha256, "crosstext2loc")
    control = packet / "dq56-control"
    require(intent["plan"] == plan and intent["lease"] == release["lease"] == read(control / "lease-claim.json")
            and release["lease"]["session_id"] == expected["session_id"]
            and release["lease"]["operation_id"] == expected["operation_id"]
            and pre["expected_operation_sha256"] == op == terminal["operation_sha256"]
            and pre["verified_plan_sha256"] == plan_sha256 and pre["exclusive_pipeline_checked"] is True
            and pre["samples"] and not pre["blocking_vmstat_deltas"] and not pre["foreign_cuda_processes"]
            and not pre["ollama_models"], "preflight y reserva")
    ct.Port.verify_memory_margin(pre)
    ident = read(state_dir / "identity.json")
    proc, end = post["process"], post["dq_post_exit"]
    require(terminal["status"] == "SUCCEEDED" and terminal["release_verified"] is True
            and terminal["runtime_profile"] == ct.CPU_PROFILE and end["cgroup_state"] == "removed"
            and digest(post) == terminal["postflight_sha256"] == release["postflight_sha256"]
            and post["lease_operation_sha256"] == ident["operation_sha256"] == op
            and post["policy_sha256"] == expected["policy_sha256"]
            and end["invocation_id"] == proc["execution_id"] == release["execution_id"] == ident["invocation_id"]
            and end["launch_pid"] == ident["pid"] and end["unit"] == ident["unit"]
            and end["cgroup_path"] == ident["cgroup_path"] and post["timed_out"] is False
            and all(post[k] is True for k in ("resource_release_verified", "policy_compliant",
                                             "exclusive_lease_verified", "worker_close_verified"))
            and post["cuda_pids"] == [] and proc["terminated"] is True and proc["exit_code"] == 0
            and all(proc[k] is False for k in ("running", "oom_killed", "restarting")), "postflight")
    execution = packet / "execution"
    run = read(execution / "receipt.json")
    armed = read(control / "armed")
    ranking = read(execution / "ranking.json")
    require(run["operation_sha256"] == armed["operation_sha256"] == op and run["identity"] == armed
            and armed["host_unit_pid"] == ident["pid"] and all(
                armed[k] == ident[k] for k in ("unit", "invocation_id", "cgroup_path"))
            and run["cuda_initialized"] is False and run["device_profile"] == ct.CPU_PROFILE
            and type(run["forwards"]) is type(run["model_loads"]) is int and run["forwards"] == run["model_loads"] == 1
            and isfinite(run["wall_seconds"]) and 0 < run["wall_seconds"] <= plan["timeout_seconds"]
            and digest(ranking) == ranking_sha256 == terminal["ranking_sha256"] == run["ranking_sha256"],
            "ejecución y resultado")
    phases = run["phase_seconds"]
    require(phases.keys() == {"preparation", "load", "encode_and_release", "rank_and_persist"}
            and all(type(t) in (float, int) and isfinite(t) and t >= 0 for t in phases.values()),
            "tiempos por fase")
    projected = ReleasedProjection(profile, require_cpu=True)(
        {"stage": "retrieval"}, {"query": {"text": inputs["text"]}},
        {"ranking": ranking, "runtime_profile": CT2L_CPU_PROFILE})
    require(len(projected["results"]) == 1671, "galería")
    require(all((left["cosine_similarity"] != right["cosine_similarity"]
                 or left["candidate_id"] < right["candidate_id"])
                for left, right in zip(ranking["rows"], ranking["rows"][1:])), "desempate de CT2L")
    raw = (control / "monitor.jsonl").read_bytes()
    monitor = post["host_snapshot"]["memory_monitor"]
    require(sha256(raw).hexdigest() == monitor["sha256"] and len(raw) == monitor["bytes"]
            and monitor["version"] == "atlas-dq56-memory-monitor-v4-close-v2", "monitor íntegro")
    lines = raw.splitlines(keepends=True)
    require(len(lines) >= 3, "cobertura")
    rows, samples = peak._samples(b"".join(lines[:-1]), op)
    tail = json.loads(lines[-1])
    ack = read(control / "close-ack.json")
    exited = read(control / "worker-exited.json")
    require(ack["contract"] == exited["contract"] == "atlas-dq56-supervised-close-v1"
            and exited["pid"] == ident["pid"] and exited["exit_code"] == 0 and exited["operation_sha256"] == op
            and sha256((control / "worker-exited.json").read_bytes()).hexdigest()
            == ack["worker_exited_sha256"] == rows[-1]["worker_exited_sha256"]
            and ack["sample_sha256"] == sha256(lines[-2]).hexdigest()
            and rows[0]["monotonic_ns"] <= exited["monotonic_ns"] <= ack["monotonic_ns"] == rows[-1]["monotonic_ns"]
            and tail["cgroup_memory"] is tail["cgroup_memory_current"] is None
            and 0 < tail["monotonic_ns"] - ack["monotonic_ns"] <= 3 * peak.SECOND
            and len({(s["device"], s["inode"]) for s in samples}) == 1, "acuse y retirada")
    full = rows + [tail]
    # El armado nativo fija la primera muestra antes de que arranque CT2L.
    require(rows[0]["memory_guard_reason"] == "baseline" and all(
        r["historical_ct2l_guard"] == {"triggers": [], "warning": None} for r in full[1:]
    ), "control histórico de CT2L")
    require(all(row["operation_sha256"] == op and row["memory_monitor_version"] == monitor["version"]
                and row["memory_guard"] == "OK" and row["compute_context_count"] == 0
                and not row["blocking_vmstat_deltas"] and not row["cuda"] and not row["ollama"]
                and row["host_available_bytes"] >= 40 * peak.GIB for row in full), "vigilancia")
    result = dict(operation=op, plan=plan_sha256, native_monitor_sha256=monitor["sha256"], ranking=ranking_sha256,
                  release=release_sha256, preflight=digest(pre), postflight=digest(post), cgroup_removed=True,
                  worker_seconds=run["wall_seconds"], phase_seconds=phases,
                  final_events=rows[-1]["cgroup_memory"]["events"],
                  monitored_ns=tail["monotonic_ns"]-rows[0]["monotonic_ns"],
                  host=pressure_summary(full, local=False), cgroup=pressure_summary(rows, local=True),
                  swap_host_bytes=[full[0]["swap_used_bytes"], full[-1]["swap_used_bytes"]],
                  minimum_available=min(row["host_available_bytes"] for row in full),
                  sample_max_bytes=max(s["current"] for s in samples), live_samples=len(samples),
                  peak_bytes=None, cpu_usage_us=None, swap_current=None, peak_verified=False,
                  dispatch_allowed=False, certifies_composition=False, authority_verified=False)
    if peak_sha256 is not None:
        require(valid_sha(peak_sha256), "sello independiente del pico")
        proof = peak.reconcile(plan, control, terminal, release, monitor_sha256=monitor["sha256"],
                               receipt_sha256=peak_sha256, release_sha256=digest(release))
        receipt = proof["peak_receipt"]
        require(type(receipt["cpu_usage_us"]) is int and receipt["cpu_usage_us"] > 0
                and type(receipt["swap_current"]) is int and receipt["swap_current"] == 0
                and 0 < receipt["at_ns"] - ack["monotonic_ns"] <= 3 * peak.SECOND, "consumo al cierre")
        result.update(peak_bytes=receipt["peak"], cpu_usage_us=receipt["cpu_usage_us"], swap_current=0,
                      peak_verified=True, peak_sha256=peak_sha256, samples=proof["samples"],
                      peak_receipt=receipt, monitor=receipt["monitor"])
    return result
