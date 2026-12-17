#!/usr/bin/env python3
"""Completa CT2L CPU de H33 a partir del E0 GB10 publicado y liberado."""

import argparse
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
from threading import Event
from time import monotonic
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))

from scripts import resume_ordinary_after_ct2l_memory as resume
from scripts.dq56_ordinary_driver_probe import write_once
from scripts.prepare_ordinary_dq56_candidates import binding
from scripts.qualify_ordinary_ct2l_cpu import CPU_PROFILE, SOURCE, build
from scripts.run_ordinary_dialoguevpr import bound
from src.tfg_phase0 import dialogue_text_blocks as blocks
from src.tfg_phase0.dq56_ordinary_gate import require
from src.tfg_phase0.pgx_supervisor_dispatch import bounded_file

BASE = ROOT / ".runtime/mvp-general-development"
H33 = "36a99ceb-6de0-440f-8e37-ed678b721153"
WORKSPACE = BASE / "h33-hybrid-checkpoint-20261203"
ORDINARY = BASE / "dialoguevpr-ordinary-stable-memory-r3-20261202/scope.json"
ORDINARY_SHA256 = 'f211c5eca6c05fb6f9b283f59bf23646007987f7915f9771c15624a30408e6d4'
ARCHIVE = BASE / "no-dialogue-validation-20261202/final-result.json"


def prepare(check):
    from backend.atlas_api.dialogue_pgx_projection import ReleasedProjection
    from research.dq_pilot_stage_lease_v1 import StageLease
    from scripts import pgx_native_ct2l as ct2l
    from scripts.pgx_materialize_operation_mount import OperationMounts
    from src.tfg_phase0.expansion_profile import ExpansionProfile

    lease = StageLease.for_host()
    scope = resume.read(bound({"path": str(ORDINARY), "sha256": ORDINARY_SHA256}))
    for field in ("mount_configuration", "local_custody"):
        bound(scope[field])
    custody = resume.recovered.read(scope["local_custody"])
    lock = (lease.root / "lease.lock").stat()
    require(custody["lease"] == str(lease.root) and lock.st_uid == os.geteuid()
            and (lock.st_dev, lock.st_ino) == (custody["lock_device"], custody["lock_inode"]),
            "StageLease divergente")
    summary = resume.read(ARCHIVE)["h33"]
    source_path = bound({"path": str(BASE / f"expanded-interactive/sessions/{H33}.json"),
                         "sha256": summary["source_sha256"]})
    session = resume.read(source_path)
    query, = session["queries"]
    text, ranking, *_ = session["workers"]
    native = text["terminal"]["telemetry"]["supervisor_terminal"]
    release_path = lease.root / (native["operation_sha256"] + ".release.json")
    qwen_release = resume.read(release_path)
    require(session["id"] == H33 and session["round"] == 0 and not session["turns"]
            and session["status"] == "completed" and session["stop_code"] == "DIALOGUE_DISABLED"
            and query["status"] == "READY_FOR_CT2L" and query["state_sha256"] == blocks.digest(session["text_state"])
            and text["status"] == text["terminal"]["status"] == native["status"] == "SUCCEEDED"
            and text["terminal"]["released"] is True and native["ground_truth_used"] is False
            and native["release"]["policy_compliant"] is True and qwen_release["cgroup_state"] == "removed"
            and qwen_release["terminal_sha256"] == blocks.digest(native)
            and ranking["terminal"]["released"] is True, "H33 E0 no acredita Qwen y CT2L anterior")

    profile_asset = scope["ct2l_assets"]["profile"]
    profile = ExpansionProfile(ROOT, bound(profile_asset), profile_asset["sha256"])
    cpu_input = {**scope["ct2l_static_input"], "profile": CPU_PROFILE, "assets": scope["ct2l_assets"],
                 "text": query["text"], "text_sha256": blocks.text_digest(query["text"]),
                 "qwen_terminal_sha256": blocks.digest(native),
                 "text_admission_sha256": blocks.digest(query),
                 "interpretation_sha256": blocks.digest(session["text_proposals"][0]),
                 "description_sha256": session["text_state"]["original"]["sha256"]}
    if check:
        print("H33 E0 y liberación verificados. Cero inferencias.", flush=True)
        return 0
    workspace = WORKSPACE
    workspace.mkdir(mode=0o700)
    expected = {
        "contract_version": 'atlas-dq-supervised-operation-v1',
        "component": "crosstext2loc", "configuration_sha256": profile.seal,
        "ground_truth_used": False, "input": cpu_input, "input_sha256": blocks.digest(cpu_input),
        "mode": "real", "model": scope["ct2l_model"], "model_revision": scope["ct2l_model"]["cvg_commit"],
        "operation_id": str(uuid4()), "policy_sha256": ct2l.visual.POLICY_SHA256, "session_id": H33, "stage": "E0",
    }
    plan = build(ct2l, expected, files=ct2l.QUALIFIED_ASSETS, image_id=None)
    operation = plan["operation_sha256"]
    folder = workspace / "packets" / operation
    folder.mkdir(parents=True, mode=0o700)
    mounts = resume.recovered.read(scope["mount_configuration"])
    mounts["packets"] = str(folder.parent)
    cfg = mounts["profiles"]["ct2l-text"]
    cfg.update(entry=str(SOURCE), entry_sha256=binding(SOURCE)["sha256"])
    cfg["bindings"].append({"source": str(SOURCE), "target": str(SOURCE), "type": "file"})
    settings = workspace / "mounts.json"
    write_once(settings, mounts)
    write_once(folder / "pending.json", {"expected": expected, "plan": plan})
    end = datetime.now(timezone.utc) + timedelta(minutes=10)
    approval = {"contract_version": "atlas-dq53-operator-approval-v1", "operation_sha256": operation,
                "plan_sha256": blocks.digest(plan), "mode": "real", "approved": True,
                "maximum_launches": 1, "expires_at": end.isoformat()}
    seal = sha256(ct2l.native_bytes(approval)).hexdigest()
    authorization = folder / "authorization.operator.json"
    write_once(authorization, {"authorization": approval, "approved_sha256": seal})
    materializer = OperationMounts(settings, binding(settings)["sha256"],
                                   publisher_uid=os.geteuid(), packet_uid=os.geteuid())
    mount, raw = materializer.build(session=H33, profile="ct2l-text", expected=expected, plan=plan,
                                   native_approval_sha256=binding(authorization)["sha256"])
    view = json.loads(raw)
    view.update(devices=[], arguments=["--worker", *view["arguments"]])
    ct2l.mounted.validate(view)
    write_once(mount, view)
    fingerprint = binding(mount)["sha256"]
    write_once(workspace / "scope.json", {"plan_sha256": blocks.digest(plan), "mount": binding(mount),
               "source_session": binding(source_path), "qwen_release": binding(release_path),
               "qwen_launches": 0, "loads": 1, "forwards": 1, "retries": 0, "ground_truth_used": False,
               "worker": binding(SOURCE), "runner": binding(Path(__file__))})

    class Port(ct2l.Port):
        def __init__(self):
            files = ct2l.bound_assets(cpu_input, verify_all=False)
            ct2l.ClosingHostPort.__init__(self, plan=plan, packet=folder, checkpoint=files["checkpoint"],
                control=folder / "dq56-control", output=folder / "execution", fetch_expected=lambda: expected,
                lease=lease, python=Path(scope["ct2l_python"]))
            self.document, self.fingerprint = mount, fingerprint
            self.cancelled, self.ct2l_guard = Event(), ct2l.CT2LMemoryGuard()

        def verify_packet(self):
            require(resume.read(folder / "pending.json") == {"expected": expected, "plan": plan},
                    "Paquete CT2L CPU sustituido")
            ct2l.bound_assets(cpu_input, verify_all=False)

        def verify_view(self, current):
            require(ct2l.mounted.load_plan(mount, fingerprint) == view and not view["devices"]
                    and view["operation_sha256"] == current["operation_sha256"],
                    "Montaje fuera del perfil CT2L CPU")

    class Supervisor(ct2l.Supervisor):
        build_plan = staticmethod(lambda expected, **kwargs: build(ct2l, expected, **kwargs))

        @staticmethod
        def _terminal(expected, verdict, postflight, output):
            status, rank_hash = verdict["status"], None
            if status == "SUCCEEDED":
                status = "FAILED"
                try:
                    native_rank, receipt = (json.loads(bounded_file(output / name, os.geteuid(), limit=1024**2))
                                            for name in ("ranking.json", "receipt.json"))
                    ReleasedProjection(profile).retrieval({"query": query}, {"ranking": native_rank})
                    require(postflight["policy_compliant"] and postflight["resource_release_verified"]
                            and receipt["operation_sha256"] == operation and receipt["identity"]
                            == resume.read(folder / "dq56-control/armed")
                            and receipt["device_profile"] == CPU_PROFILE and receipt["cuda_initialized"] is False
                            and receipt["model_loads"] == receipt["forwards"] == 1
                            and receipt["ranking_sha256"] == blocks.digest(native_rank), "Recibo CT2L CPU divergente")
                    status, rank_hash = "SUCCEEDED", receipt["ranking_sha256"]
                except (KeyError, OSError, TypeError, ValueError):
                    pass
            return {"operation_id": expected["operation_id"], "operation_sha256": operation, "status": status,
                    "ranking_sha256": rank_hash, "postflight_sha256": blocks.digest(postflight),
                    "release_verified": postflight["resource_release_verified"]}

    port = Port()
    port.verify_view(plan)
    port.verify_packet()
    supervisor = Supervisor(state=workspace / "state", inbox=folder / "inbox", lease=lease, worker=port)
    started = monotonic()
    with resume.recovered.ComputeOccupancy() as occupancy, resume.recovered.controlled_host(occupancy, end):
        require(occupancy.count() == 0 and not lease.owner.exists(), "Host ocupado antes de CT2L CPU")
        print("H33 CT2L CPU FP32 bajo DQ56.", flush=True)
        terminal = supervisor.run(expected, plan, authorization=approval, approved_sha256=seal, output=port.output)
        if not (lease.root / f"{operation}.release.json").is_file() and terminal["status"] != "SUCCEEDED":
            terminal = supervisor.reconcile(expected, output=port.output)
    released = lease.root / f"{operation}.release.json"
    require(terminal["release_verified"] and resume.read(released)["terminal_sha256"] == blocks.digest(terminal)
            and resume.read(released)["cgroup_state"] == "removed", "Liberación CT2L sin acreditar")
    write_once(workspace / "retrieval.json", {"terminal": terminal, "release": binding(released),
                                              "wall_seconds": monotonic() - started})
    print(terminal["status"], flush=True)
    return int(terminal["status"] != "SUCCEEDED")


def finish():
    from dataclasses import asdict
    from scripts.prepare_f53_selector_qualification import paths
    paths()
    from backend.atlas_api.dialogue_pgx_projection import ReleasedProjection
    from backend.atlas_api.dialogue_refinement import ExpansionRefinement, refinement, visual_claims
    from backend.atlas_api.dialogue_refinement_conditioned import admit_conditioned_extraction
    from src.tfg_phase0.dialogue_visual_refinement import combine_visual_refinement, prepare_visual_refinement
    from src.tfg_phase0.expansion_profile import ExpansionProfile
    from src.tfg_phase0.osm_candidate_scoring import EvidenceWeight, ScoringPolicy, score_verification
    from src.tfg_phase0.osm_refinement_adapter import VLMInput
    from src.tfg_phase0.refinement_pipeline import OptionalStage, RefinementModules, run_refinements

    work = WORKSPACE
    result = resume.read(work / "retrieval.json")
    terminal = result["terminal"]
    release = resume.read(bound(result["release"]))
    require(terminal["status"] == "SUCCEEDED" and terminal["release_verified"] is True
            and release["terminal_sha256"] == blocks.digest(terminal) and release["cgroup_state"] == "removed",
            "El ranking CPU carece de terminal admitido")
    scope = resume.read(work / "scope.json")
    session = resume.read(bound(scope["source_session"]))
    ranking_path = work / "packets" / terminal["operation_sha256"] / "execution/ranking.json"
    ranking = resume.read(ranking_path)
    require(terminal["ranking_sha256"] == blocks.digest(ranking), "Ranking CPU divergente")
    source_scope = resume.read(bound({"path": str(ORDINARY), "sha256": ORDINARY_SHA256}))
    profile_asset = source_scope["ct2l_assets"]["profile"]
    profile = ExpansionProfile(ROOT, bound(profile_asset), profile_asset["sha256"])
    projected = ReleasedProjection(profile).retrieval({"query": session["queries"][0]}, {"ranking": ranking})
    previous = session["refinement_handoff"]
    old_ranking = previous["refinement_result"]["last_valid_ranking"]
    metadata = {row["candidate_id"]: row for row in old_ranking["results"]}
    rows = [{**metadata[row["candidate_id"]], **row} for row in ranking["rows"]]
    reserve = [row["candidate_id"] for row in ranking["reserve"]]
    if "cuda" in old_ranking:
        old_ranking = {key: value for key, value in old_ranking.items() if key != "cuda"}
    new_ranking = {**old_ranking, "results": rows, "reserve_top50": reserve, "visible_top10": reserve[:10],
                   "operation_sha256": terminal["operation_sha256"], "device": "CPU/FP32"}
    handoff = {
        "refinement_result": {**previous["refinement_result"], "last_valid_ranking": new_ranking,
                              "original_ct2l_ranking": new_ranking, "reserve_top_n": reserve},
        "provenance": {**previous["provenance"], "session_id": str(uuid4()), "source_session_id": H33,
                       "source_session_sha256": scope["source_session"]["sha256"]},
    }
    source = refinement(handoff)
    refiner = ExpansionRefinement(profile, work, None, None, allow_network=False, max_visual_views=4)
    cancelled = Event()
    admission = admit_conditioned_extraction(source, handoff["provenance"]["session_id"])
    require(admission["status"] in {"coverage_blocked", "admitted"}, "El caso requiere selector F5.3 GB10")
    claims = tuple(row.claim for row in admission["decisions"] if row.status == "eligible")
    started = monotonic()
    osm_verification = refiner.verification(source, claims, cancelled)
    scored = score_verification(osm_verification, ScoringPolicy(
        "osm-positive-provisional", {claim.claim_id: EvidenceWeight(1.0) for claim in claims
                                     if claim.relation == "inside"},
        .1, minimum_coverage=.5, mode="positive"))
    scores = {row.candidate_id: asdict(row) for row in scored.candidate_scores}
    osm_order = tuple(cid for cid in scored.candidate_order if cid in set(reserve))
    osm = OptionalStage(osm_order, scores, {"f53_status": admission["status"]}, scored.fallback_reason)
    if admission["status"] == "coverage_blocked":
        require(not claims and osm_order == tuple(reserve) and osm.fallback, "Fallback OSM divergente")
    osm_time = monotonic() - started
    outcomes = {}

    def summarize(name, modules, visual=None):
        stage = run_refinements(handoff, modules, osm=lambda _: osm, vlm=(lambda *_: visual) if visual else None)
        outcomes[name] = {key: stage[key] for key in ("execution_states", "visible_top10", "final_order")}

    summarize("V01", RefinementModules())
    summarize("V02", RefinementModules(osm=True))
    notes = {"status": "pending", "historical_tasks_reused": {}}
    old_ids = [row["candidate_id"] for row in previous["refinement_result"]["last_valid_ranking"]["results"][:10]]
    if set(old_ids) == set(reserve[:10]):
        baseline = BASE / "no-dialogue-validation-20261202"
        archived = session["refinement"]["vlm"]["evidence"]
        old_tasks = {row["task_id"]: row for row in archived["plan"]["physical"]["tasks"]}
        historical = {tid: (task, archived["physical_results"][tid]) for tid, task in old_tasks.items()}
        visual = resume.read(baseline / "v03-new-visual/result.json")
        visual_receipt = visual["receipt"]
        visual_release = resume.read(ROOT / ".runtime/stagelease" / f"{visual_receipt['operation_sha256']}.release.json")
        require(visual["status"] == "SUCCEEDED" and visual_receipt["postflight"]["policy_compliant"]
                and visual_release["cgroup_state"] == "removed"
                and visual_release["terminal_sha256"] == visual_receipt["terminal_sha256"],
                "Liberación de los veredictos de V03 divergente")
        historic_plan = resume.read(baseline / "h33-v03-plan.json")
        photos = {}
        for association in historic_plan["associations"]:
            cid = association["candidate_id"]
            photo = historic_plan["assets"][association["image_id"]]
            photo_identity = visual["views"][cid]["record"]
            require(photo["sha256"] == photo_identity["image_sha256"]
                    and photo_identity["quality_decision"] == "ACCEPT", "Gate archivado divergente")
            photos.setdefault(cid, []).append(photo)
        for task in historic_plan["physical"]["tasks"]:
            tid = task["task_id"]
            if tid not in historical:
                native, = (record for item in visual["views"].values() for record in item["records"]
                           if record["image_sha256"] == task["image_sha256"]
                           and record["claim_id"] == task["claim"]["claim_id"])
                historical[tid] = (task, {**native, "source": "supervised_joint_cuda_bf16",
                                         "physical_task_id": tid, "image_id": native["image_sha256"],
                                         "atomic_claim_id": native["claim_id"]})
        checked = visual_claims(source)[:4]
        neutral = refiner.verification(source, (), cancelled)
        raw_scores = score_verification(neutral, ScoringPolicy("osm-disabled", {}, 0))

        for name, enabled in (("V03", False), ("V04", True)):
            inputs = VLMInput(neutral, "gb10_ats_joint", photos,
                              osm_candidate_order=osm_order if enabled else tuple(reserve),
                              osm_candidate_scores=scored.candidate_scores if enabled else raw_scores.candidate_scores,
                              osm_fallback_reason=osm.fallback if enabled else raw_scores.fallback_reason,
                              cartographic_provenance=handoff["provenance"]["catalog_identity"],
                              dialogue_provenance=handoff["provenance"])
            plan = prepare_visual_refinement(inputs, checked)
            tasks = plan["physical"]["tasks"]
            if not tasks or any(task["task_id"] not in historical or historical[task["task_id"]][0] != task
                                for task in tasks):
                notes["reason"] = "La selección visual actual no coincide con los veredictos publicados"
                continue
            physical = {task["task_id"]: historical[task["task_id"]][1] for task in tasks}
            require(all(record["status"] == "valid" for record in physical.values()), "Veredicto previo no admitido")
            merged = combine_visual_refinement(inputs, plan, physical, beta_visual=.1)
            summarize(name, RefinementModules(osm=enabled, vlm=True),
                      OptionalStage(merged["vlm_order"], merged["scores"], merged, merged["fallback"]))
            notes["historical_tasks_reused"][name] = len(physical)
        if all(name in outcomes for name in ("V03", "V04")):
            notes["status"] = "historical_evidence_reused"
    else:
        notes["reason"] = "El Top-10 CPU cambió de composición y requiere selección visual propia"
    write_once(work / "variants.json", {
        "kind": "continuation_from_released_qwen_e0", "h33_e0": scope["source_session"],
        "ct2l_cpu": binding(ranking_path), "rank_validation": len(projected["results"]),
        "top10_order_equal_before_refinement": old_ids == reserve[:10],
        "reserve_overlap": len(set(reserve) & set(old_ranking["reserve_top50"])),
        "f53_conditioned": admission["status"], "f53_coverage": admission["coverage"],
        "osm_cpu_seconds": osm_time, "visual": notes, "variants": outcomes,
        "new_qwen_loads": 0, "new_ct2l_forwards": 1, "new_vlm_inferences": 0,
    })
    print(" ".join(outcomes), notes["status"], flush=True)
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--finish", action="store_true")
    args = parser.parse_args()
    os.umask(0o077)
    if args.finish:
        return finish()
    scope = resume.read(bound({"path": str(ORDINARY), "sha256": ORDINARY_SHA256}))
    resume.configure(scope)
    return prepare(args.check)


if __name__ == "__main__":
    raise SystemExit(main())
