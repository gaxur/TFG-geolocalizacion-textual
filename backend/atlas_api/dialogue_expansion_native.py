"""Recuperación conjunta en el supervisor nativo de CrossText2Loc."""

from hashlib import sha256
import json
from math import isfinite
import os
from pathlib import Path
from subprocess import SubprocessError

from research.dq_pilot_supervised_v1 import from_ct2l_postflight

from src.tfg_phase0.expansion_profile import GALLERY, SIZE, checksum

from .dialogue_native import (
    NativeWorkers, PreflightDiagnostics, SEQUENTIAL_GB10, Terminal, blocks, ct2l, digest, host, local_path,
    read, record_live_preflight, require,
)
from .settings import ROOT


WORKER = ROOT / "scripts/run_interactive_expansion_ct2l.py"


def validate_result(expected, operation_sha, result):
    inputs = expected["input"]
    rows = result["ranking"]
    ids = [row["candidate_id"] for row in rows]
    require(result["operation_sha256"] == operation_sha
            and result["profile_sha256"] == expected["configuration_sha256"]
            and result["catalog_identity"] == inputs["catalog_identity"]
            and result["query_id"] == inputs["query_id"] and result["query"]["text"] == inputs["text"]
            and result["gallery_id"] == GALLERY and result["candidate_count"] == len(rows) == len(set(ids)) == SIZE
            and result["exhaustive"] is True and result["ground_truth_used"] is False
            and result["text_loader"]["id"] == "direct_mmap_text"
            and digest(sorted(ids)) == inputs["candidate_set_sha256"]
            and rows == sorted(rows, key=lambda row: (-row["cosine_similarity"], row["candidate_id"]))
            and all(row["rank"] == index and isfinite(row["cosine_similarity"])
                    and -1 <= row["cosine_similarity"] <= 1 for index, row in enumerate(rows, 1)),
            "Salida CT2L incompatible con la operación y el catálogo fijados")
    return rows


def launch_plan(expected, *, files, image_id):
    session, stage, component, op_id = (
        expected[key] for key in ("session_id", "stage", "component", "operation_id")
    )
    inputs = expected["input"]
    require(expected["contract_version"] == ct2l.OPERATION and expected["mode"] == "real"
            and expected["ground_truth_used"] is False and component == "crosstext2loc"
            and expected["model"] == ct2l.CT2L_IDENTITY
            and expected["model_revision"] == ct2l.CT2L_IDENTITY["cvg_commit"]
            and expected["policy_sha256"] == ct2l.POLICY_SHA256
            and ct2l.TypeAdapter(ct2l.OperationId).validate_python(op_id) == op_id
            and stage in ("E0", "E1", "E2", "E3")
            and image_id == ct2l.IMAGE_ID and expected["configuration_sha256"] == files["profile"]
            and inputs["query_id"] == f"{session}-{stage}" and inputs["language"] == "en"
            and inputs["gallery_ids"] == [GALLERY] and inputs["k"] == SIZE
            and 0 < len(inputs["text"].strip()) <= 2400
            and inputs["text_sha256"] == blocks.text_digest(inputs["text"])
            and expected["input_sha256"] == digest(inputs)
            and all(ct2l.HEX_RE.fullmatch(value) for value in files.values()),
            "Operación conjunta divergente")
    return {"contract_version": "atlas-dq-ct2l-expansion-plan-v1",
            **{key: expected[key] for key in ("session_id", "stage", "operation_id", "mode",
                                             "policy_sha256", "configuration_sha256", "model_revision")},
            "operation_sha256": digest(expected), "files": files, "image_id": image_id,
            "container_name": f"atlas-dq-ct2l-{op_id}", "timeout_seconds": ct2l.TIMEOUT,
            "maximum_launches": 1, "retries": 0}


class ExpansionSupervisor(ct2l.CT2LSupervisor):
    build_plan = staticmethod(launch_plan)

    @staticmethod
    def _terminal(expected, verdict, observed, output):
        status, raw = verdict["status"], None
        if status == "SUCCEEDED":
            status = "FAILED"
            if observed["policy_compliant"]:
                try:
                    blob = (output / "expanded-ranking.json").read_bytes()
                    validate_result(expected, digest(expected), json.loads(blob))
                    raw, status = blob, "SUCCEEDED"
                except (ValueError, RuntimeError, KeyError, TypeError, OSError):
                    pass
        commit = {**{key: expected[key] for key in ("session_id", "operation_id", "configuration_sha256")},
                  "operation_sha256": digest(expected), "status": status,
                  "postflight_sha256": digest(observed), "result_sha256": sha256(raw).hexdigest() if raw else None}
        return from_ct2l_postflight(expected, commit=commit, postflight=observed, output_bytes=raw)


class ExpansionPort(ct2l.DockerCT2LPort):
    def __init__(self, expected, plan, target, *, lease, fetch_expected, profile, cancelled):
        super().__init__(expected, plan, target, lease=lease, fetch_expected=fetch_expected)
        self.profile = profile
        self.cancelled = cancelled

    @staticmethod
    def asset_hashes(profile, target):
        resource, clip, _ = ct2l.target_paths(target)
        model = read(ct2l.CONFIG)["model"]
        paths = {"profile": profile.path, "worker": WORKER,
                 "validation": ROOT / "scripts/validate_expansion_gallery.py",
                 "profile_loader": ROOT / "src/tfg_phase0/expansion_profile.py",
                 "adapter": Path(__file__), "port": Path(ct2l.__file__),
                 "runtime": ct2l.ROOT / "src/tfg_phase0/crosstext2loc_runtime.py",
                 "host": host.HOST_CODE, "lifecycle": ct2l.ROOT / "research/dq_pilot53_supervisor.py",
                 "stage_lease": ct2l.LEASE_CODE, "checkpoint": resource / model["checkpoint"],
                 "clip": clip, "utils": resource / model["cvg_text_root"] / "utils.py"}
        for region, parts in profile.manifests.items():
            paths.update({f"{region}_{key}": path for key, path in parts.items()})
        hashes = {key: checksum(path) for key, path in paths.items()}
        require(hashes["checkpoint"] == ct2l.CT2L_IDENTITY["checkpoint_sha256"]
                and hashes["clip"] == ct2l.CT2L_IDENTITY["clip_sha256"]
                and hashes["profile"] == profile.seal, "Recursos de modelo divergentes")
        return {**hashes, "target": digest(target), "memory_guard": digest(ct2l.RECLAIM_LIMITS)}

    def preflight(self, plan, *, observe=None):
        def check(criterion, observed, threshold, reason):
            if observed != threshold:
                if observe is not None:
                    observe(criterion, observed, threshold, None, reason)
                require(False, reason)

        self._live()
        check("ct2l_asset_hashes", self.asset_hashes(self.profile, self.target), plan["files"], "Activos CT2L divergentes")
        image = host.command("docker", "image", "inspect", plan["image_id"],
                             "--format", "{{.Id}} {{.Architecture}}").strip()
        check("ct2l_image_and_architecture", image, f"{plan['image_id']} arm64", "Imagen CT2L divergente")
        check("cgroup_v2_controllers", (host.CGROUPS / "cgroup.controllers").is_file(), True,
              "cgroup v2 no verificable")
        check("exclusive_pipeline_checked", host._other_pipeline_absent(), True, "Otro proceso del pipeline activo")
        check("ollama_models", host.ollama_models(), [], "Ollama tiene modelos residentes")
        options = {"on_sample": lambda sample: observe("sample", None, None, sample)} if observe else {}
        return {**host._stable(self.output.parent, **options), "exclusive_pipeline_checked": True,
                "expected_operation_sha256": digest(self.fetch_expected()), "verified_plan_sha256": digest(plan)}

    def _create_command(self):
        plan = self.plan
        target = Path("/workspace/project")
        runtime = ct2l.ROOT / "src/tfg_phase0/crosstext2loc_runtime.py"
        command = super()._create_command()
        mount = command.index(f"{ct2l.ROOT}:/workspace/project:ro")
        command[mount] = f"{ROOT}:{target}:ro"
        end = command.index("/workspace/project/scripts/dq_supervised_ct2l_worker.py")
        return [*command[:end], str(target / WORKER.relative_to(ROOT)),
                str(target / self.profile.path.relative_to(ROOT)), plan["image_id"], plan["files"]["utils"],
                str(target / runtime.relative_to(ROOT)), plan["operation_sha256"]]

    def _diagnostic_sample(self, identity, state, sample, started):
        if self.cancelled.is_set():
            raise InterruptedError("Operación cancelada")
        return super()._diagnostic_sample(identity, state, sample, started)


class ExpansionWorkers(NativeWorkers):
    def __init__(self, root, profile, *, automatic_approval=True, pgx_worker=None):
        from .dialogue_interactive import ApprovedStage, InteractiveAdmission
        from .dialogue_native import qwen

        if pgx_worker is not None and automatic_approval:
            raise ValueError("El despacho protegido requiere autorización del supervisor Atlas")
        inventory_directory = os.getenv("ATLAS_EXPANSION_PHOTO_INVENTORY")
        super().__init__(root, external_acquisition=bool(inventory_directory), protected_dispatch=pgx_worker is not None)
        self.profile = profile
        self.interactive_panel = None
        self.acquisition = None
        if inventory_directory:
            from src.tfg_phase0.interactive_mapillary import InteractiveMapillary
            from src.tfg_phase0.interactive_photo_cache import InteractivePhotoCache
            from src.tfg_phase0.mapillary_coverage import MapillaryClient, MapillaryClientConfig
            photo_root = Path(inventory_directory).resolve(strict=True)
            inventory = {row["image_id"]: row for name in profile.manifests
                         for row in read(photo_root / f"{name}-metadata.json")}
            client = MapillaryClient(config=MapillaryClientConfig(
                max_pages=1, page_limit=250, max_retries=0, timeout_seconds=12, request_interval_seconds=.5,
            )) if os.getenv("MAPILLARY_ACCESS_TOKEN") else None
            cache = InteractivePhotoCache(root.parent / "photos")
            self.acquisition = InteractiveMapillary(client, cache, inventory, profile.cells,
                                                    exclusions=self.photo_exclusions)
        if self.acquisition is not None:
            from .dialogue_sessions import atomic

            acquisition = self.acquisition
            original_selector = self.select_panel

            from .dialogue_panel import InsufficientPanel

            def select_panel(payload, cancelled):
                reference = f"{payload['session_id']}:{payload['round']}"
                try:
                    selected, report = acquisition.acquire(payload["candidates"], reference=reference, cancelled=cancelled)
                    directory = self.root / "photo-audits" / payload["session_id"]
                    directory.mkdir(parents=True, mode=0o700, exist_ok=True)
                    atomic(directory / f"E{payload['round']}.json", report)
                    return original_selector(payload, selected_views=selected)
                except InsufficientPanel as shortage:
                    details = report["candidates"]
                    shortage.technical_acquisition = any(
                        row["availability_reason"] == "acquisition_error" for row in details if not row["available"]
                    )
                    raise
                finally:
                    acquisition.cache.release(reference)

            self.interactive_panel = select_panel
        from scripts import qwen_gb10_supervised_text as cuda_text

        qwen_cuda_configurations = [cuda_text.CONFIGURATION]
        if self.text_prefill_mlp_tokens is not None:
            qwen_cuda_configurations.append(cuda_text.TEXT_PREFILL_CONFIGURATION)
        self.approval = InteractiveAdmission(self.lease, frozenset({
            ApprovedStage("qwen", qwen.QWEN_IDENTITY["revision"], qwen.QWEN_CPU_CONFIG_SHA256,
                          qwen.POLICY_B_SHA256),
            *(ApprovedStage("qwen", qwen.QWEN_IDENTITY["revision"], configuration, cuda_text.POLICY_SHA256)
              for configuration in qwen_cuda_configurations),
            ApprovedStage("crosstext2loc", ct2l.CT2L_IDENTITY["cvg_commit"], profile.seal, ct2l.POLICY_SHA256),
        })) if automatic_approval else None
        if pgx_worker is not None:
            from .dialogue_pgx_projection import CT2L_CPU_LABEL

            self.ports.update(text=pgx_worker, retrieval=pgx_worker, question=pgx_worker)
            self.protected_dispatch = True
            if pgx_worker.refinement_profiles:
                self.protected_refinement_dispatch = pgx_worker.refinement
            self.retrieval_profile = CT2L_CPU_LABEL

    def panel(self, operation, payload, cancelled):
        if self.interactive_panel is None:
            return super().panel(operation, payload, cancelled)
        from .dialogue_panel import InsufficientPanel

        try:
            result = self.interactive_panel(payload, cancelled)
        except InterruptedError:
            return Terminal(**operation, status="CANCELLED", released=True)
        except InsufficientPanel as error:
            return Terminal(**operation, status="INCOMPLETE_PANEL", released=True, reason=str(error), telemetry={
                "panel_coverage": {"available": error.available, "minimum": error.minimum,
                                   "technical_acquisition": error.technical_acquisition},
            })
        except (OSError, ValueError, KeyError, TypeError) as error:
            return Terminal(**operation, status="INCOMPLETE_PANEL", released=True, reason=str(error))
        return Terminal(**operation, status="SUCCEEDED", released=True, result=result)

    def prepare_stage(self, operation, payload, cancelled):
        from .dialogue_interactive import InteractiveDeferred
        from .dialogue_sessions import atomic
        from .dialogue_workers import StageStopped

        if operation["stage"] == "question":
            if self.question_profile != SEQUENTIAL_GB10:
                raise StageStopped("DIALOGUE_RESOURCES_UNQUALIFIED", "Perfil GB10 secuencial sin habilitar")
            return super().prepare_stage(operation, payload, cancelled)
        if self.approval is None:
            return super().prepare_stage(operation, payload, cancelled)
        root = self.root / operation["operation_id"]
        root.mkdir(mode=0o700, exist_ok=True)
        factory = self.text if operation["stage"] == "text" else self.retrieval
        diagnostics = PreflightDiagnostics(self.lease, "preparation")
        try:
            stage, port = factory(operation, payload, root, cancelled)
            diagnostics.bind(stage.plan, digest(stage.expected))
            diagnostics.check = "interactive_admission"

            def preflight(_plan):
                self.preflight(operation, stage, port, root, diagnostics=diagnostics)
                report = read(root / "preflight.json")
                return {"status": report["status"], **report["proof"]}

            approved = self.approval.prepare(operation, stage, profile="interactive",
                                             preflight=preflight, cancelled=cancelled)
            record_live_preflight(self.lease, port, root)
            atomic(root / "interactive-approval.json", {
                "authorization": approved.authorization, "approved_sha256": approved.approved_sha256,
                "maximum_launches": 1, "retries": 0,
            })
            return approved
        except InteractiveDeferred as error:
            atomic(root / "preparation-error.json", diagnostics.measure(error.stop_code, str(error)))
            raise StageStopped(error.stop_code, str(error)) from error
        except (ValueError, OSError, KeyError, RuntimeError, TypeError, SubprocessError) as error:
            atomic(root / "preparation-error.json", diagnostics.measure("PREFLIGHT_FAILED", str(error)))
            raise StageStopped("PREFLIGHT_FAILED", str(error)) from error

    def retrieval(self, operation, payload, root, cancelled):
        clip = local_path("CLIP_WEIGHTS_PATH", Path.home() / ".cache/clip/ViT-L-14-336px.pt")
        text = payload["query"]["text"]
        sid = f"dq-iterative-{operation['session_id']}"
        identity = self.profile.area["catalog_identity"]
        require(payload["catalog_identity"] == identity, "Un cambio de catálogo requiere una sesión nueva")
        inputs = {"query_id": f"{sid}-E{operation['round']}", "language": "en", "gallery_ids": [GALLERY],
                  "k": SIZE, "text": text, "text_sha256": blocks.text_digest(text),
                  "catalog_identity": identity, "candidate_set_sha256": digest(sorted(self.profile.ids)),
                  **{key: payload[key] for key in ("qwen_terminal_sha256", "interpretation_sha256", "description_sha256")}}
        if "text_admission_sha256" in payload:
            inputs["text_admission_sha256"] = payload["text_admission_sha256"]
        expected = self.expected(operation, "crosstext2loc", ct2l.CT2L_IDENTITY,
                                 ct2l.CT2L_IDENTITY["cvg_commit"], self.profile.seal, ct2l.POLICY_SHA256, inputs)
        target = {"resource_root": str(ROOT), "clip": str(clip), "output": str(root / "execution"),
                  "loader": "direct_mmap_text"}
        plan = launch_plan(expected, files=ExpansionPort.asset_hashes(self.profile, target), image_id=ct2l.IMAGE_ID)
        self.seal(root, expected, plan)
        port = ExpansionPort(expected, plan, target, lease=self.lease, fetch_expected=self.live(root, cancelled),
                             profile=self.profile, cancelled=cancelled)

        def project(native):
            ranking = native["result"]
            rows = validate_result(expected, plan["operation_sha256"], ranking)
            return {"gallery_id": GALLERY, "candidate_count": SIZE, "exhaustive": True, "native_ranking": ranking,
                    "results": [{"candidate_id": row["candidate_id"], "rank": row["rank"], "lat": row["latitude"],
                                 "lon": row["longitude"], "score": row["cosine_similarity"]} for row in rows]}

        return self.stage(ExpansionSupervisor, port, operation, expected, plan, root, project)
