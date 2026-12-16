"""Coordinación local de una trayectoria Flexible autorizada por su manifiesto."""

from datetime import datetime, timedelta, timezone
from hashlib import sha256
import os
from pathlib import Path
from time import monotonic

from scripts import pgx_native_ct2l as ct2l, pgx_native_dq as dq, pgx_native_qwen as qwen
from scripts.pgx_materialize_operation_mount import OperationMounts
from src.tfg_phase0 import dialogue_text_blocks as blocks, pgx_trajectory_scope as scope
from src.tfg_phase0 import qwen_cartographic_normalization as textual
from src.tfg_phase0.expansion_profile import ExpansionProfile
from src.tfg_phase0.pgx_native_session import bound_native_session
from src.tfg_phase0.pgx_observer_dispatch import fixed_file
from src.tfg_phase0.pgx_supervisor_dispatch import bounded_file, decode, expiry, valid_sha
from src.tfg_phase0.private_photo_exclusion import PhotoExclusion, excludes_photo
from src.tfg_phase0.qwen_cartographic_blocks import operation_input

from . import dialogue_ct2l_exact as exact
from .dialogue_handoff import project_expanded_refinement
from .dialogue_native import NativeWorkers, SEQUENTIAL_GB10
from .dialogue_panel import ADAPTIVE_PROFILE, ProfileBPanel
from .dialogue_pgx_projection import CT2L_CPU_LABEL, CT2L_CPU_PROFILE, ReleasedProjection
from .dialogue_sessions import DialogueSessions
from .dialogue_workers import StageStopped, Terminal


PORTS = {"text": ("qwen-text", qwen), "retrieval": ("ct2l-text", ct2l), "question": ("dq-question", dq)}
STAGES = {"qwen": "text", "ct2l": "retrieval", "panel": "panel", "dq_pilot": "question"}


def seal(path, content):
    fixed_file(path, blocks.canonical_bytes(content) + b"\n", limit=8 * 1024**2)


def read(path):
    return decode(bounded_file(path, os.geteuid(), limit=8 * 1024**2))


def slot_round(row):
    return int(row["id"][-1]) - (row["kind"] in {"panel", "dq_pilot"})


def slot_id(operation):
    stage, index = operation["stage"], operation["round"]
    return {"text": f"qwen-e{index}", "retrieval": f"ct2l-e{index}",
            "panel": f"panel-q{index + 1}", "question": f"dq-q{index + 1}"}[stage]


class CompoundAuthorization:
    def __init__(self, path, manifest, permission):
        self.path, self.manifest, self.permission = path, manifest, permission
        self.fixed = manifest["fixed_inputs"]

    def previous(self, row, session, prefix):
        kind, slot = row["kind"], row["id"]
        index = slot_round(row)
        if kind == "answer":
            turn = session["turns"][index - 1]
            body = {key: turn[key] for key in ("round", "question", "clarifications", "answer")}
            if not isinstance(body["answer"], str) or not body["answer"].strip():
                raise StageStopped("ANSWER_REQUIRED")
            return self.issue(slot, blocks.digest(body), blocks.digest(row), session, prefix=prefix), body, body, {}
        record, = (r for r in session["workers"] if r["operation"]["stage"] == STAGES[kind]
                   and r["operation"]["round"] == index)
        operation, native = record["operation"], record["terminal"]
        result = NativeWorkers.validate(operation, native)
        issued = read(self.path / f"{slot}.json")
        if issued["input_sha256"] != operation["input_sha256"]:
            raise StageStopped("COMPOUND_INPUT_DIVERGENT")
        if kind == "qwen":
            decision = session["text_admissions"][str(index)]
            if decision["admitted_units"] is None or decision["raw_output"] != result["raw_output"]:
                raise StageStopped("COMPOUND_TEXT_NOT_ADMITTED")
        elif kind == "ct2l":
            decision = session["rankings"][index]
            if decision["ranking"] != result:
                raise StageStopped("COMPOUND_RANKING_DIVERGENT")
        elif kind == "panel":
            decision = session["panels"][index]
            if any(decision[key] != value for key, value in result.items()):
                raise StageStopped("COMPOUND_PANEL_DIVERGENT")
        else:
            decision = session["turns"][index]
            if (decision["question"], decision["clarifications"]) != (result["main_question"], result["clarifications"]):
                raise StageStopped("COMPOUND_QUESTION_DIVERGENT")
            decision = {key: decision[key] for key in ("round", "question", "clarifications")}
        return issued, result, decision, native["telemetry"].get("dispatch_release", {})

    def record(self, row, session, prefix):
        issued, output, decision, release = self.previous(row, session, prefix)
        terminal_sha = release.get("terminal_sha256", blocks.digest(output))
        release_sha = release.get("release_sha256", blocks.digest(decision))
        if row["kind"] in {"qwen", "ct2l", "dq_pilot"} and not (
            valid_sha(release.get("terminal_sha256")) and valid_sha(release.get("release_sha256"))
        ):
            raise StageStopped("RELEASE_UNVERIFIED")
        terminal = scope.terminal(issued, status="ADMITTED_AND_RELEASED", output_sha256=blocks.digest(output),
                                  validated_decision_sha256=blocks.digest(decision),
                                  native_terminal_sha256=terminal_sha, release_sha256=release_sha)
        saved = {"operation": issued, "terminal": terminal}
        seal(self.path / f"{row['id']}.terminal.json", saved)
        prefix.append(saved)

    def issue(self, slot, input_sha, plan_sha, session, *, prefix=None):
        if prefix is None:
            prefix = []
            for row in self.manifest["stage_order"]:
                if row["id"] == slot:
                    break
                self.record(row, session, prefix)
        now = datetime.now(timezone.utc)
        result = scope.child(self.manifest, self.permission, prefix, self.fixed,
                             stage_id=slot, input_sha256=input_sha, plan_sha256=plan_sha, now=now)
        stamp = self.path / "started.json"
        if slot == "qwen-e0" and not stamp.exists():
            seal(stamp, {"started_at": now.isoformat()})
        deadline = min(expiry(self.permission["expires_at"]), expiry(read(stamp)["started_at"]) +
                       timedelta(seconds=self.manifest["limits"]["schedule_stop_after_s"]))
        if now + timedelta(seconds=result["budget"]["timeout_s"]) > deadline:
            raise StageStopped("COMPOUND_WINDOW_EXPIRED")
        seal(self.path / f"{slot}.json", result)
        return result


class OrdinaryWorkers(NativeWorkers):
    def __init__(self, path, manifest, permission):
        super().__init__(path / "sessions", external_acquisition=True)
        self.manifest = manifest
        self.cartographic_fidelity = True
        self.question_profile, self.compact_history = SEQUENTIAL_GB10, True
        self.dq_runtime = manifest["dq_runtime"]
        self.authority = CompoundAuthorization(path, manifest["coordinator"], permission)
        self.workspace = path
        self.profile = ExpansionProfile(Path(manifest["project"]), Path(manifest["ct2l_assets"]["profile"]["path"]),
                                        manifest["ct2l_assets"]["profile"]["sha256"])
        require_cpu = manifest["ct2l_static_input"]["profile"] == ct2l.CPU_PROFILE
        self.project_result = ReleasedProjection(self.profile, require_cpu=require_cpu)
        if require_cpu:
            self.retrieval_profile = CT2L_CPU_LABEL
        mount = manifest["mount_configuration"]
        self.mounts = OperationMounts(mount["path"], mount["sha256"],
                                      publisher_uid=os.geteuid(), packet_uid=os.geteuid())
        self.packets = self.mounts.packets
        self.packets.mkdir(mode=0o700, exist_ok=True)
        self.photo_exclusions = PhotoExclusion.load(manifest["exclusion"]["path"], manifest["photo_exclusion_sha256"])
        pool = read(Path(manifest["photo_pool"]["path"]))
        self.inventory = {row["image_id"]: row for row in pool["photos"]}
        self.closed_selector = ProfileBPanel({"images": []}, None, path / "panels", exclusions=self.photo_exclusions)

    def snapshot(self):
        return read(self.workspace / "sessions" / (self.manifest["coordinator"]["session_id"] + ".json"))

    def panel(self, operation, payload, cancelled):
        from src.tfg_phase0.interactive_mapillary import photo_options

        self.authority.issue(slot_id(operation), blocks.digest(payload), blocks.digest("closed-photo-pool"), self.snapshot())
        options = photo_options(payload["candidates"], {key: row["metadata"] for key, row in self.inventory.items()})
        slots = {}
        for choices in options.values():
            for choice in choices:
                if cancelled.is_set():
                    raise StageStopped("CANCELLED")
                item = self.inventory[choice["global_record_id"]]
                blob = Path(self.manifest["photo_blobs"]) / item["sha256"]
                raw = bounded_file(blob, os.geteuid(), limit=2 * 1024**2)
                camera = choice["camera"]
                if (len(raw) != item["size_bytes"] or sha256(raw).hexdigest() != item["sha256"]
                        or excludes_photo(self.photo_exclusions, camera, image_id=item["image_id"],
                                          sequence_id=camera["sequence_id"], content=raw)):
                    raise StageStopped("PHOTO_POOL_DIVERGENT")
                slots[(choice["rank"], item["image_id"])] = {**choice, "path": blob, "provenance": camera}
        result = self.closed_selector(payload, selected_views=slots)
        return Terminal(**operation, status="SUCCEEDED", released=True, result=result)

    def materialize(self, operation, payload, cancelled):
        stage, index = operation["stage"], operation["round"]
        if stage == "text" and index == 0:
            packet = read(Path(self.manifest["e0_packet"]["path"]))
            return packet["expected"], packet["plan"]
        if stage == "text":
            inp = operation_input(payload["state"], payload["turns"], arm="flexible", units_only=True)
            if inp["request"] != payload["request"]:
                raise StageStopped("COMPOUND_PROMPT_DIVERGENT")
            expected = self.expected(operation, "qwen", qwen.original.qwen.BLOCK_MODEL,
                                     qwen.original.qwen.QWEN_IDENTITY["revision"], qwen.original.CONFIGURATION,
                                     qwen.original.POLICY_SHA256, inp)
            expected.update(checkpoint=self.manifest["qwen_checkpoint"],
                            text_independent_runtime=self.manifest["dq_runtime"],
                            cartographic_fidelity={"format": textual.format_binding(inp["request"])})
            return expected, qwen.original.build(expected, files=qwen.original.text_assets(expected), image_id=None)
        if stage == "retrieval":
            text = payload["query"]["text"]
            parents = {key: payload[key] for key in ("text_admission_sha256", "qwen_terminal_sha256",
                                                     "interpretation_sha256", "description_sha256")}
            if not all(valid_sha(value) for value in parents.values()):
                raise StageStopped("COMPOUND_TEXT_NOT_ADMITTED")
            inp = {**self.manifest["ct2l_static_input"], **parents, "assets": self.manifest["ct2l_assets"],
                   "text": text, "text_sha256": blocks.text_digest(text)}
            expected = self.expected(operation, "crosstext2loc", self.manifest["ct2l_model"],
                                     self.manifest["ct2l_model"]["cvg_commit"], self.profile.seal,
                                     ct2l.visual.POLICY_SHA256, inp)
            return expected, ct2l.build(expected, files=ct2l.QUALIFIED_ASSETS, image_id=None)
        scratch = self.root / operation["operation_id"]
        scratch.mkdir(mode=0o700, exist_ok=True)
        return self.prepare_visual(operation, payload, scratch, mounted_packets=self.packets)

    def ct2l_dependencies(self, expected, plan, mount, folder):
        if expected["component"] != "crosstext2loc" or getattr(self, "protected_dispatch", False):
            return None
        try:
            return {"input_sha256": exact.compute_identity(expected, plan, ct2l.CPU_PROFILE),
                    "mount_sha256": exact.resource_identity(decode(mount), folder)}
        except (OSError, ValueError, KeyError, TypeError):
            return None

    def exact_ct2l(self, operation, payload, expected, dependencies):
        if dependencies is None or operation["round"] == 0:
            return None
        session = self.snapshot()
        admission = session.get("text_admissions", {}).get(str(operation["round"]))
        if (not admission or payload.get("text_admission_sha256") != blocks.digest(admission)
                or admission.get("final_verdict", {}).get("decision") != "keep_previous"
                or admission.get("admitted_units") != []):
            return None
        for origin in reversed(session["workers"]):
            previous = origin["operation"]
            if (previous["stage"] != "retrieval" or previous["session_id"] != operation["session_id"]
                    or previous["round"] >= operation["round"] or origin["status"] != "SUCCEEDED"):
                continue
            try:
                terminal = origin["terminal"]
                recorded = terminal["telemetry"]
                if recorded.get("ct2l_dependencies") != dependencies:
                    continue
                saved = read(self.workspace / f'{previous["operation_id"]}.packet.json')
                native_key = saved["native"]
                if saved["operation"] != previous or not valid_sha(native_key):
                    continue
                source = self.packets / native_key
                package = read(source / "pending.json")
                old_expected, old_plan = package["expected"], package["plan"]
                if (old_expected["operation_id"] != previous["operation_id"]
                        or old_expected["stage"] != f'E{previous["round"]}'
                        or old_expected["session_id"] != expected["session_id"]
                        or native_key != blocks.digest(old_expected)
                        or old_plan != ct2l.build(old_expected, files=ct2l.QUALIFIED_ASSETS, image_id=None)
                        or exact.compute_identity(old_expected, old_plan, ct2l.CPU_PROFILE) != dependencies["input_sha256"]):
                    continue
                released, release_sha = exact.physical_origin(
                    self.lease.root / f"{native_key}.release.json",
                    self.workspace / "native-state" / native_key / "decision.json",
                    old_expected, recorded["dispatch_release"],
                )
                ranking = decode(bounded_file(source / "execution/ranking.json", os.geteuid(), limit=1024**2))
                if blocks.digest(ranking) != released["ranking_sha256"] or released.get("runtime_profile") != CT2L_CPU_PROFILE:
                    continue
                result = {**self.project_result.retrieval(payload, {"ranking": ranking}), "runtime_profile": CT2L_CPU_PROFILE}
                if result != self.validate(previous, terminal):
                    continue
            except (OSError, ValueError, KeyError, TypeError, StageStopped):
                continue
            proof = {"contract": exact.CONTRACT, "destination": operation, "destination_sha256": blocks.digest(expected),
                     "origin_operation_sha256": native_key, "origin_terminal_sha256": blocks.digest(released),
                     "origin_release_sha256": release_sha, "ranking_sha256": released["ranking_sha256"],
                     "dependencies": dependencies, "native_launches": 0, "model_forwards": 0}
            release = {"status": "SUCCEEDED", "terminal_sha256": blocks.digest(proof), "release_sha256": release_sha}
            return result, proof, release
        return None

    def run(self, operation, payload, cancelled):
        key = operation["operation_id"]
        pointer = self.workspace / f"{key}.packet.json"
        profile, module = PORTS[operation["stage"]]
        if pointer.exists():
            saved = read(pointer)
            if saved["operation"] != operation:
                raise StageStopped("COMPOUND_INPUT_DIVERGENT")
            native_key = saved["native"]
            packet = read(self.packets / native_key / "pending.json")
            expected, plan = packet["expected"], packet["plan"]
        else:
            expected, plan = self.materialize(operation, payload, cancelled)
            native_key = blocks.digest(expected)
        native_session = bound_native_session(profile, expected, operation["session_id"])
        if (native_key != blocks.digest(expected) or expected["operation_id"] != key
                or expected["stage"] != f"E{operation['round']}" or operation["input_sha256"] != blocks.digest(payload)):
            raise StageStopped("COMPOUND_INPUT_DIVERGENT")
        grant = self.authority.issue(slot_id(operation), operation["input_sha256"], blocks.digest(plan), self.snapshot())
        if (plan["timeout_seconds"] != grant["budget"]["timeout_s"]
                or plan["cgroup_memory_max"] != grant["budget"]["memory_bytes"] or plan["image_id"] is not None
                or plan["maximum_launches"] != 1 or plan["retries"] != 0):
            raise StageStopped("COMPOUND_BUDGET_DIVERGENT")
        folder = self.packets / native_key
        folder.mkdir(mode=0o700, exist_ok=True)
        seal(folder / "pending.json", {"expected": expected, "plan": plan})
        seal(pointer, {"operation": operation, "native": native_key})
        approval_path = folder / "authorization.operator.json"
        if not approval_path.exists():
            end = min(expiry(self.authority.permission["expires_at"]), datetime.now(timezone.utc) +
                      timedelta(seconds=grant["budget"]["timeout_s"] + 30))
            auth = {"contract_version": "atlas-dq53-operator-approval-v1", "operation_sha256": native_key,
                    "plan_sha256": blocks.digest(plan), "mode": "real", "approved": True,
                    "maximum_launches": 1, "expires_at": end.isoformat()}
            seal(approval_path, {"authorization": auth, "approved_sha256": qwen.original.file_digest(qwen.native_bytes(auth))})
        auth_sha = sha256(approval_path.read_bytes()).hexdigest()
        mount = self.mounts.materialize(session=operation["session_id"], profile=profile, expected=expected,
                                       plan=plan, native_approval_sha256=auth_sha)
        dispatch = {"scope": {"native_operation_sha256": native_key, "plan_sha256": blocks.digest(plan),
                              "session_id": native_session, "timeout_seconds": plan["timeout_seconds"],
                              "native_approval_sha256": auth_sha, "mount_sha256": sha256(mount).hexdigest()}}
        started = monotonic()
        dependencies = self.ct2l_dependencies(expected, plan, mount, folder)
        launch_intent = folder / "dispatch-intent.json"
        reuse_path = folder / "ct2l-exact-reuse.json"
        if not launch_intent.exists():
            reuse = self.exact_ct2l(operation, payload, expected, dependencies)
            if reuse is not None and dependencies == self.ct2l_dependencies(expected, plan, mount, folder):
                if cancelled.is_set():
                    raise StageStopped("CANCELLED")
                result, proof, release = reuse
                seal(reuse_path, proof)
                return Terminal(**operation, status="SUCCEEDED", released=True, result=result, telemetry={
                    "dispatch_release": release, "stage_wall_seconds": monotonic() - started,
                    "supervisor_terminal": {name: release[name] for name in ("terminal_sha256", "release_sha256")},
                    "ct2l_exact_reuse": proof,
                })
        if reuse_path.exists():
            raise StageStopped("COMPOUND_REUSE_DIVERGENT")
        dependency_path = folder / "ct2l-start-dependencies.json"
        outbox = self.workspace / "released"
        adapter = module.Adapter(self.packets, self.workspace / "native-state", self.lease.root, outbox,
                                 stability_monitor=getattr(self, "stability_monitor", None))
        if launch_intent.exists():
            if read(launch_intent) != dispatch:
                raise StageStopped("COMPOUND_DISPATCH_DIVERGENT")
            release = adapter.recover(native_key, dispatch)
        else:
            if cancelled.is_set():
                raise StageStopped("CANCELLED")
            if dependencies is not None and not dependency_path.exists():
                seal(dependency_path, {"plan_sha256": blocks.digest(plan), "dependencies": dependencies})
            seal(launch_intent, dispatch)
            release = adapter.run(native_key, dispatch, cancelled)
        telemetry = {"dispatch_release": release, "stage_wall_seconds": monotonic() - started,
                     "supervisor_terminal": {"terminal_sha256": release["terminal_sha256"],
                                             "release_sha256": release["release_sha256"]}}
        if release["status"] != "SUCCEEDED":
            return Terminal(**operation, status=release["status"], released=True, telemetry=telemetry)
        raw = bounded_file(outbox / (native_key + ".json"), os.geteuid(), limit=1024**2)
        result = decode(raw)
        if (sha256(raw).hexdigest() != release["output_sha256"] or result["session_id"] != native_session
                or result["operation_sha256"] != native_key
                or result["native_terminal_sha256"] != release["terminal_sha256"]
                or result["release_sha256"] != release["release_sha256"]):
            raise StageStopped("COMPOUND_PROJECTION_DIVERGENT")
        projected = self.project_result(operation, payload, result)
        if dependencies is not None:
            try:
                continuity = read(dependency_path) == {"plan_sha256": blocks.digest(plan), "dependencies": dependencies}
            except (OSError, ValueError):
                continuity = False
            if continuity and dependencies == self.ct2l_dependencies(expected, plan, mount, folder):
                telemetry["ct2l_dependencies"] = dependencies
        return Terminal(**operation, status="SUCCEEDED", released=True, result=projected, telemetry=telemetry)


class OrdinarySessions(DialogueSessions):
    def new_operation(self, session, name, payload):
        if name == "text" and session["round"] == 0:
            return self.workers.manifest["e0_operation"].copy()
        return super().new_operation(session, name, payload)

    def ranking_checkpoint(self, session, query, ranking):
        return {**super().ranking_checkpoint(session, query, ranking),
                "catalog_identity": self.workers.profile.area["catalog_identity"]}

    def finish_ranking(self, session, event, code):
        if event.is_set() or session["round"] != 3 or code != "MAX_ROUNDS":
            raise StageStopped("COMPOUND_HANDOFF_INCOMPLETE")
        handoff = project_expanded_refinement(session, code, self.workers.profile)
        row = self.workers.manifest["coordinator"]["stage_order"][-1]
        issued = self.workers.authority.issue("handoff", blocks.digest(handoff), blocks.digest(row), session)
        sha = blocks.digest(handoff)
        receipt = scope.terminal(issued, status="ADMITTED_AND_RELEASED", output_sha256=sha,
                                 validated_decision_sha256=sha, native_terminal_sha256=sha, release_sha256=sha)
        seal(self.workers.workspace / "handoff.json", handoff)
        seal(self.workers.workspace / "handoff.terminal.json", {"operation": issued, "terminal": receipt})
        session["refinement_handoff"] = handoff
        super().finish_ranking(session, event, code)
