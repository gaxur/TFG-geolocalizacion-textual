"""Importación interna de un E0 verificado en un almacén privado de desarrollo."""
from functools import partial
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from threading import Event
from uuid import UUID

from PIL import Image, ImageOps

from src.tfg_phase0 import dialogue_text_blocks as blocks, dq_iterative_context
from src.tfg_phase0.private_photo_exclusion import HEX64, PhotoExclusion

from .dialogue_catalogs import ExpansionSessions
from .dialogue_sessions import QUESTION_REVIEW, Conflict, DialogueSessions, public
from .dialogue_supervised import rejected_question_status
from .dialogue_workers import PANEL_SIZE, StagePending, StageStopped, operation_for


ORDINARY_Q1 = "ordinary_from_persisted_e0"


def check_archived_q1_panel(source_path, panel, ranking, exclusions, *, minimum, ordinary=False,
                            require_ten=True):
    """Valida los JPEG y la exclusión sin abrir un almacén ni encolar trabajo."""
    if exclusions is None and not ordinary:
        raise ValueError("Falta el manifiesto sellado de exclusión fotográfica")
    DialogueSessions.validate_panel(panel, ranking["results"][:PANEL_SIZE], "supervised",
                                    profile="B_adaptive", minimum=minimum)
    if (require_ten and len(panel["images"]) != PANEL_SIZE) or panel["ranking_sha256"] != blocks.digest(ranking):
        raise ValueError("El panel archivado debe corresponder al Top-10 original")
    media = Path(panel["media_directory"])
    archive_panels = (source_path.parent.parent / "operations" / "panels").resolve(strict=True)
    if not media.is_absolute() or media != media.resolve(strict=True) or media.parent != archive_panels:
        raise ValueError("Directorio de JPEG ajeno al expediente de origen")
    photos = {}
    pixel_hashes = set()
    source_pixel_hashes = set()
    excluded = False
    for image in panel["images"]:
        path = media / image["logical_path"]
        content = path.read_bytes() if not path.is_symlink() and path.parent == media else b""
        if len(content) != image["size_bytes"] or sha256(content).hexdigest() != image["sha256"]:
            raise ValueError("JPEG archivado divergente")
        with Image.open(BytesIO(content)) as decoded:
            if decoded.format != "JPEG" or decoded.size != (image["width"], image["height"]):
                raise ValueError("Formato o dimensiones del JPEG divergentes")
            with ImageOps.exif_transpose(decoded).convert("RGB") as rgb:
                pixels = sha256(rgb.tobytes()).hexdigest()
        source_pixels = image.get("provenance", {}).get("pixel_sha256")
        if pixels in pixel_hashes or source_pixels in source_pixel_hashes:
            raise ValueError("El panel contiene píxeles duplicados")
        pixel_hashes.add(pixels)
        if source_pixels is not None:
            source_pixel_hashes.add(source_pixels)
        if exclusions is not None and exclusions.excludes(
            source=image["source"], image_id=image["image_id"], sequence_id=image["sequence_id"],
            url=image.get("provenance", {}).get("original") or f"https://www.mapillary.com/app/?pKey={image['image_id']}",
            hashes=(image["source_sha256"], image["sha256"]), content=content,
        ):
            excluded = True
        photos[image["logical_path"]] = content
    if excluded:
        raise ValueError("El panel persistido contiene una fotografía excluida")
    return photos


class CheckpointSessions(ExpansionSessions):
    """Un solo inicio de desarrollo, con los terminales anteriores en su archivo."""

    def __init__(self, root, workers, area, *, observe_question=None, **kwargs):
        if root.parent.stat().st_mode & 0o077:
            raise ValueError("El directorio de importación debe ser privado")
        if observe_question is None:
            from research import dq_pilot56_host as host
            from .dialogue_passive_window import observe_question_window

            observe_question = partial(observe_question_window, host, workers.lease, root.parent)
        self.observe_question = observe_question
        super().__init__(root, workers, area, **kwargs)

    def start(self, *args, **kwargs):
        raise Conflict("Este almacén admite únicamente continuaciones internas de DialogueVPR")

    def retry_resources(self, session_id):
        raise Conflict("El expediente de desarrollo admite un solo intento por etapa")

    def replay_retrieval(self, session_id):
        raise Conflict("El expediente de desarrollo admite un solo intento por etapa")

    def resume_pending(self):
        with self.lock:
            for path in self.root.glob("*.json"):
                self.resume_waiting(self.load(path.stem))

    def import_q1(self, session_id, source_path: Path, proof: dict, *, authorization_sha256: str):
        """Verifica el material admitido offline y encola Q1 con un UUID nuevo."""
        if not HEX64.fullmatch(authorization_sha256):
            raise ValueError("Falta la huella de la autorización de sesión")
        session, panel, photos = self._project_q1(session_id, source_path, proof)
        with self.lock:
            self._require_empty_store()
            self._stage_panel(session, panel, photos)
            self._record_import(session, proof, authorization_sha256, kind="functional_from_persisted_e0")
            self.enqueue(session)
            return public(session)

    def _project_q1(self, session_id, source_path, proof, *, ordinary=False):
        if str(UUID(session_id)) != session_id or session_id == proof["source_session_id"]:
            raise ValueError("La importación requiere un UUID nuevo")
        exclusions = self.workers.photo_exclusions
        if not ordinary and not isinstance(exclusions, PhotoExclusion):
            raise ValueError("Falta el manifiesto sellado de exclusión fotográfica")
        if source_path.is_symlink() or (ordinary and source_path != source_path.resolve(strict=True)):
            raise ValueError("Ruta de origen divergente")
        raw = source_path.read_bytes()
        source_sha = sha256(raw).hexdigest()
        mode = ORDINARY_Q1 if ordinary else "offline_functional_checkpoint_projection"
        if (source_sha != proof["source_snapshot_sha256"] or proof["mode"] != mode
                or proof["ground_truth_used"] is not False
                or (not ordinary and proof["same_prompt_and_processor"] is not True)
                or proof["sessions_created"] != 0 or proof["model_launches"] != 0):
            raise ValueError("El archivo de origen o su comprobación offline divergen")
        source = json.loads(raw)
        modules = {"dialogue": True, "osm": True, "vlm": True}
        session = self.new_session(session_id, source["description"], source["mode"], modules)
        status = ("stopped", "INVALID_QUESTION") if ordinary else ("cancelled", "USER_CANCELLED")
        if (source["id"] != proof["source_session_id"]
                or (source["round"], source["status"], source["stop_code"]) != (0, *status)
                or source["turns"] or source.get("finish_requested") or self.refinement_handoff is None
                or source.get("automatic_abstention", False) is not False
                or any(source[key] != session[key] for key in (
                    "source", "reserve_size", "search_area", "profile",
                    "admission_policy", "visual_profile", "visual_minimum", "flexible_units_only",
                    "interactive_modules",
                ))):
            raise ValueError("El perfil activo y el expediente E0 divergen")
        query, = source["queries"]
        entry, = source["rankings"]
        stored_panel, = source["panels"]
        proposal, = source["text_proposals"]
        retrieval = source["workers"][1]
        terminal = retrieval["terminal"]
        native = terminal["telemetry"]["supervisor_terminal"]
        ranking = self.workers.validate(retrieval["operation"], terminal)
        self.validate_ranking(ranking, session)
        panel = {key: value for key, value in stored_panel.items() if key != "round"}
        text_state = source["text_state"]
        text_worker = source["workers"][0]
        text_terminal = text_worker["terminal"]
        self.workers.validate(text_worker["operation"], text_terminal)
        text_native = text_terminal["telemetry"]["supervisor_terminal"]
        if (source["mode"] != "normal" or source["source"] != "supervised"
                or self.reserve_size != 50 or self.visual_profile != "B_adaptive"
                or query["status"] != "READY_FOR_CT2L" or query["state_sha256"] != blocks.digest(text_state)
                or text_state["original"]["literal"] != session["description"]
                or query["text_sha256"] != blocks.text_digest(query["text"])
                or query["effective_token_ids_sha256"] != proof["effective_token_ids_sha256"]
                or any((row["operation"]["stage"], row["operation"]["round"], row["operation"]["session_id"])
                       != (stage, 0, source["id"])
                       for stage, row in (("text", text_worker), ("retrieval", retrieval)))
                or any(item["ground_truth_used"] is not False or item["release"]["policy_compliant"] is not True
                       for item in (text_native, native))
                or blocks.digest(native) != proof["ct2l_terminal_sha256"] or ranking["native_ranking"] != native["result"]
                or blocks.digest({key: value for key, value in entry.items() if key != "spatial_consensus"})
                != blocks.digest(self.ranking_checkpoint(session, query, ranking))
                or (len(ranking["results"]), len(entry["reserve"])) != (1671, 50)
                or stored_panel != {"round": 0, **panel}):
            raise ValueError("El linaje de texto, ranking y panel Q1 diverge")

        session.update(text_state=text_state, queries=[query], rankings=[entry], text_proposals=[proposal])
        self.refinement_handoff(session, "checkpoint_import")
        if ordinary:
            self._verify_ordinary_origin(source_path, source, proof, panel)
        photos = check_archived_q1_panel(source_path, panel, ranking, exclusions, minimum=self.visual_minimum,
                                        ordinary=ordinary)
        return session, panel, photos

    @staticmethod
    def _verify_ordinary_origin(source_path, source, proof, panel):
        """Acredita una sesión ordinaria humana y su rechazo anterior de Q1."""
        expanded = source_path.parent.parent
        origin = expanded.parent

        def artifact(path):
            if path != path.resolve(strict=True):
                raise ValueError("Artefacto de origen divergente")
            return path.read_bytes()

        request = artifact(origin / "request.json")
        scope = artifact(origin / "session-scope.pending.json")
        auth = json.loads(artifact(origin / "authorization.session.json"))
        report_bytes = artifact(origin / "functional-report.json")
        report = json.loads(report_bytes)
        request_data, scope_data = json.loads(request), json.loads(scope)
        if (auth.get("scope") != "ordinary_functional_development" or auth.get("approved") is not True
                or auth.get("observer") != "human_user" or auth.get("source") != "mapillary"
                or auth.get("session_id") != source["id"] or request_data["id"] != source["id"]
                or request_data["description"] != source["description"]
                or auth.get("request_sha256") != sha256(request).hexdigest()
                or auth.get("scope_sha256") != sha256(scope).hexdigest()
                or Path(scope_data["environment"]["ATLAS_EXPANSION_RUNTIME"]) != expanded
                or sha256(report_bytes).hexdigest() != proof["source_report_sha256"]
                or report.get("session_sha256") != proof["source_snapshot_sha256"]
                or report.get("ground_truth_used") is not False
                or (report.get("initial_posts"), report.get("automatic_retries"), report.get("human_answers")) != (1, 0, 0)
                or any(image["source"] != "mapillary" for image in panel["images"])
                or [row["operation"]["stage"] for row in source["workers"]] != ["text", "retrieval", "panel", "question"]):
            raise ValueError("La procedencia ordinaria del expediente Q1 diverge")
        acquired, question = source["workers"][2:]
        directory = expanded / "operations" / str(UUID(question["operation"]["operation_id"]))
        decision = json.loads(artifact(directory / "execution/host-decision.json"))
        if (acquired["terminal"]["status"] != "SUCCEEDED" or not acquired["terminal"]["released"]
                or acquired["terminal"]["result"] != panel
                or question["terminal"]["status"] != "INVALID_QUESTION" or not question["terminal"]["released"]
                or decision["reason_codes"] != ["question:internal_or_ambiguous_reference"]
                or decision["request_sha256"] != proof["rejected_request_sha256"]
                or rejected_question_status(directory / "execution", proof["rejected_request_sha256"]) != "INVALID_QUESTION"):
            raise ValueError("El panel o el rechazo de Q1 no están acreditados")

    def _require_empty_store(self):
        if any(self.root.glob("*.json")) or self.cancellations:
            raise Conflict("El almacén de importación debe estar vacío")

    def _stage_panel(self, session, panel, photos, *, prepared=False):
        target = self.root.parent / "imported-panel" / session["id"]
        target.mkdir(mode=0o700, parents=True, exist_ok=prepared)
        if target != target.resolve(strict=True):
            raise ValueError("El directorio del panel importado es divergente")
        for name, content in photos.items():
            path = target / name
            if prepared and path.is_file() and not path.is_symlink() and path.read_bytes() == content:
                continue
            with path.open("xb") as output:
                output.write(content)
        panel["media_directory"] = str(target)
        session["panels"] = [{"round": 0, **panel}]

    def _record_import(self, session, proof, authorization_sha256, *, kind):
        session["checkpoint_import"] = {
            "kind": kind, "source_session_id": proof["source_session_id"],
            "source_snapshot_sha256": proof["source_snapshot_sha256"],
            "authorization_sha256": authorization_sha256, "ct2l_terminal_sha256": proof["ct2l_terminal_sha256"],
            "offline_proof_sha256": blocks.digest(proof),
            "photo_exclusion_sha256": getattr(self.workers.photo_exclusions, "seal", None),
            "panel_sha256": blocks.digest({key: value for key, value in session["panels"][0].items() if key != "round"}),
            "ground_truth_used": False,
        }

    def prepare_ordinary_q1(self, session_id, source_path, proof):
        """Proyecta el checkpoint y prepara los JPEG sin publicar ni encolar una sesión."""
        with self.lock:
            self._require_empty_store()
            session, panel, photos = self._project_q1(session_id, source_path, proof, ordinary=True)
            self._stage_panel(session, panel, photos, prepared=True)
        payload = {"panel": panel, "original": session["description"], "history": [],
                   "ranking": session["rankings"][0]["ranking"], "accumulated_description": session["queries"][0]["text"],
                   "ct2l_terminal_sha256": proof["ct2l_terminal_sha256"]}
        return session, payload

    def import_ordinary_q1(self, session_id, source_path, proof, operation, *, authorization_sha256, plan_sha256):
        """Continúa el plan nuevo y autorizado, conservando el terminal anterior."""
        if not HEX64.fullmatch(authorization_sha256) or not HEX64.fullmatch(plan_sha256):
            raise ValueError("Falta la autorización o la huella del plan de Q1")
        with self.lock:
            session, payload = self.prepare_ordinary_q1(session_id, source_path, proof)
            expected_operation = operation_for(session_id, "question", 0, session["source"], payload)
            operation_id = str(UUID(operation["operation_id"]))
            if operation != {**expected_operation, "operation_id": operation_id}:
                raise ValueError("La operación de Q1 diverge de la entrada importada")
            pending = json.loads((self.workers.root / operation_id / "pending.json").read_bytes())
            expected, plan = pending["expected"], pending["plan"]
            request = expected["input"]["request"]
            if (blocks.digest(plan) != plan_sha256 or plan["operation_sha256"] != blocks.digest(expected)
                    or expected["operation_id"] != operation_id or plan["maximum_launches"] != 1 or plan["retries"] != 0
                    or expected["input"]["ct2l_terminal_sha256"] != proof["ct2l_terminal_sha256"]
                    or request["query_id"] != f"{session_id}-E0"
                    or request["observer_context_version"] != dq_iterative_context.CONCISE_OBSERVER_VERSION):
                raise ValueError("El plan autorizado de Q1 diverge")
            self._record_import(session, proof, authorization_sha256, kind=ORDINARY_Q1)
            session["checkpoint_import"]["question_review"] = QUESTION_REVIEW
            session["workers"].append({"operation": operation, "status": "queued"})
            self.enqueue(session)
            return public(session)

    def question_panel(self, session, event, payload):
        index = session["round"]
        continuation = session.get(f"q{index + 1}_continuation")
        if continuation:
            panel = {key: value for key, value in session["panels"][index].items() if key != "round"}
            if (blocks.digest(panel) != continuation["panel_sha256"]
                    or panel["ranking_sha256"] != payload["ranking_sha256"]
                    or getattr(self.workers.photo_exclusions, "seal", None) !=
                    session["checkpoint_import"]["photo_exclusion_sha256"]):
                raise StageStopped("INCOMPLETE_PANEL", "Panel persistido divergente")
            return panel
        if session["round"] != 0:
            return super().question_panel(session, event, payload)
        panel = {key: value for key, value in session["panels"][0].items() if key != "round"}
        if (blocks.digest(panel) != session["checkpoint_import"]["panel_sha256"]
                or panel["ranking_sha256"] != payload["ranking_sha256"]
                or getattr(self.workers.photo_exclusions, "seal", None) !=
                session["checkpoint_import"]["photo_exclusion_sha256"]):
            raise StageStopped("INCOMPLETE_PANEL", "Panel Q1 persistido divergente")
        return panel

    def prepare_ordinary_q2(self, source_path, *, snapshot_sha256, report_sha256, regenerate=False):
        """Sella una operación nueva de Q2 y deja el mismo recorrido a la espera de autorización."""
        with self.lock:
            self._require_empty_store()
            source_path = Path(source_path)
            origin = source_path.parent.parent.parent
            report_path = origin / "q2-functional-report.json"
            source_bytes, report_bytes = source_path.read_bytes(), report_path.read_bytes()
            if (source_path != source_path.resolve(strict=True) or report_path != report_path.resolve(strict=True)
                    or (sha256(source_bytes).hexdigest(), sha256(report_bytes).hexdigest()) !=
                    (snapshot_sha256, report_sha256)):
                raise ValueError("El expediente de Q2 diverge del origen sellado")
            session, report = json.loads(source_bytes), json.loads(report_bytes)
            original = self.new_session(session["id"], session["description"], "normal",
                                        {"dialogue": True, "osm": True, "vlm": True})
            checkpoint = session["checkpoint_import"]
            stop_code = "INVALID_QUESTION" if regenerate else "STOPPED_MEMORY"
            if (source_path.name != f"{UUID(session['id'])}.json"
                    or (session["round"], session["status"], session["stop_code"]) != (1, "stopped", stop_code)
                    or session.get("pending") or session.get("finish_requested") or self.refinement_handoff is None
                    or session.get("automatic_abstention", False) is not False
                    or checkpoint["kind"] != ORDINARY_Q1 or checkpoint["question_review"] != QUESTION_REVIEW
                    or checkpoint["ground_truth_used"] is not False
                    or checkpoint["photo_exclusion_sha256"] != getattr(self.workers.photo_exclusions, "seal", None)
                    or any(original[key] != session[key] for key in (
                        "mode", "source", "search_area", "profile", "reserve_size", "visual_profile",
                        "visual_minimum", "admission_policy", "flexible_units_only", "interactive_modules",
                    ))):
                raise ValueError("El perfil activo y el expediente Q2 divergen")
            q1, text, retrieval, selection, *attempts = session["workers"]
            if ([(row["operation"]["stage"], row["operation"]["round"]) for row in (q1, text, retrieval, selection)]
                    != [("question", 0), ("text", 1), ("retrieval", 1), ("panel", 1)]
                    or len(attempts) != (2 if regenerate else 1)
                    or any((row["operation"]["stage"], row["operation"]["round"]) != ("question", 1)
                           for row in attempts)):
                raise ValueError("Secuencia de etapas de origen divergente")
            rejected = attempts[-1]
            for record in (q1, text, retrieval, selection):
                self.workers.validate(record["operation"], record["terminal"])
            turn, = session["turns"]
            q1_result = q1["terminal"]["result"]
            if (q1["question_review"]["status"] != "ACCEPTED" or turn["round"] != 1
                    or not isinstance(turn["answer"], str) or not turn["answer"].strip()
                    or (turn["question"], turn["clarifications"]) !=
                    (q1_result["main_question"], q1_result["clarifications"])):
                raise ValueError("La Q1 admitida y su respuesta divergen")
            e0, e1 = session["rankings"]
            ranking = e1["ranking"]
            stored_panel = session["panels"][1]
            panel = {key: value for key, value in stored_panel.items() if key != "round"}
            native = retrieval["terminal"]["telemetry"]["supervisor_terminal"]
            preservation = report["preservation"]
            prior_root = source_path.parent.parent / "operations" / str(UUID(rejected["operation"]["operation_id"]))
            panel_source = self._verify_rejected_q2(source_path, session, report, rejected, prior_root,
                                                    regenerate=regenerate)
            if (session["queries"] != [e0["query"], e1["query"]]
                    or ranking != retrieval["terminal"]["result"] or ranking["native_ranking"] != native["result"]
                    or native["release"]["policy_compliant"] is not True
                    or panel != selection["terminal"]["result"] or stored_panel["round"] != 1
                    or report["session_id"] != session["id"] or report["operation_id"] != prior_root.name
                    or not rejected["terminal"]["released"] or report["resources"]["postflight_verified"] is not True
                    or report["published_interrogatives"] or blocks.digest(ranking) != preservation["e1_ranking_sha256"]
                    or [image["logical_path"].removesuffix(".jpg") for image in panel["images"]] != preservation["image_order"]
                    or [image["sha256"] for image in panel["images"]] != preservation["image_sha256"]):
                raise ValueError("El ranking, panel o rechazo previo de Q2 divergen")
            for entry in (e0, e1):
                self.validate_ranking(entry["ranking"], session)
                if entry["reserve"] != entry["ranking"]["results"][:self.reserve_size]:
                    raise ValueError("La reserva archivada diverge del ranking exhaustivo")
            self.refinement_handoff(session, "checkpoint_import")
            check_archived_q1_panel(panel_source, panel, ranking, self.workers.photo_exclusions,
                                    minimum=self.visual_minimum, ordinary=True, require_ten=False)
            continuation = {"source_snapshot_sha256": snapshot_sha256, "source_report_sha256": report_sha256,
                            "panel_sha256": blocks.digest(panel), "prior_operation_id": prior_root.name}
            if regenerate:
                continuation["question_prompt_version"] = dq_iterative_context.ANCHORED_OBSERVER_VERSION
            return self._prepare_persisted_question(session, panel, continuation)

    def _prepare_persisted_question(self, session, panel, continuation):
        index = session["round"]
        entry = session["rankings"][index]
        payload = {"panel": panel, "original": session["description"], "history": session["turns"],
                   "ranking": entry["ranking"], "accumulated_description": entry["query"]["text"],
                   "ct2l_terminal_sha256": self.question_retrieval_hash(session)}
        if version := continuation.get("question_prompt_version"):
            payload["question_prompt_version"] = version
        operation = operation_for(session["id"], "question", index, session["source"], payload)
        try:
            self.workers.prepare_stage(operation, payload, Event())
        except StagePending as pause:
            if pause.status != "awaiting_authorization" or pause.ready_file.is_file():
                raise
            status, ready_file = pause.status, pause.ready_file
        else:
            raise ValueError("La preparación de la pregunta debe quedar pendiente de autorización")
        root = self.workers.root / operation["operation_id"]
        scope = json.loads((root / "authorization.request.json").read_bytes())
        session[f"q{index + 1}_continuation"] = continuation
        session.pop("stop_detail", None)
        session["workers"].append({"operation": operation, "status": status, "approval_scope": scope})
        session["pending"] = {"stage": "question", "ready_file": str(ready_file)}
        self.transition(session, status)
        return scope

    def prepare_q3_regeneration(self, session_id, *, snapshot_sha256, report_sha256):
        """Prepara una única regeneración de Q3 sobre E2 y su panel ya verificados."""
        with self.lock:
            session = self.load(session_id)
            source_path = self.root / f"{session_id}.json"
            report_path = self.root.parent.parent / "q3-functional-report.json"
            raw, report_bytes = source_path.read_bytes(), report_path.read_bytes()
            report = json.loads(report_bytes)
            checkpoint = session["checkpoint_import"]
            if ((sha256(raw).hexdigest(), sha256(report_bytes).hexdigest()) != (snapshot_sha256, report_sha256)
                    or (session["round"], session["status"], session["stop_code"]) != (2, "stopped", "INVALID_QUESTION")
                    or session_id in self.cancellations or session.get("q3_continuation") or session.get("pending")
                    or checkpoint["kind"] != ORDINARY_Q1 or checkpoint["question_review"] != QUESTION_REVIEW
                    or checkpoint["photo_exclusion_sha256"] != getattr(self.workers.photo_exclusions, "seal", None)
                    or len(session["turns"]) != 2 or not all(turn["answer"] for turn in session["turns"])):
                raise ValueError("El expediente de Q3 carece de un rechazo semántico recuperable")
            text, retrieval, selection, prior = session["workers"][-4:]
            if ([(row["operation"]["stage"], row["operation"]["round"]) for row in (text, retrieval, selection, prior)]
                    != [("text", 2), ("retrieval", 2), ("panel", 2), ("question", 2)]
                    or sum(row["operation"]["stage"] == "question" and row["operation"]["round"] == 2
                           for row in session["workers"]) != 1):
                raise ValueError("Se requiere una sola generación anterior de Q3")
            for record in (text, retrieval, selection, prior):
                self.workers.validate(record["operation"], record["terminal"])
            operation_id = str(UUID(prior["operation"]["operation_id"]))
            directory = self.workers.root / operation_id
            receipt = (directory / "question-review.json").read_bytes()
            review = json.loads(receipt)
            selected = session["panels"][2]
            panel = {key: value for key, value in selected.items() if key != "round"}
            ranking = session["rankings"][2]["ranking"]
            preservation = report["preservation"]
            if (report["operation_id"] != operation_id or report["session_id"] != session_id
                    or report["q3_semantic_review"]["reason_code"] != "REDUNDANT_AMBIGUOUS"
                    or report["resources"]["policy_compliant"] is not True
                    or prior["question_review"] != {"status": "REJECTED", "receipt_sha256": sha256(receipt).hexdigest()}
                    or review["reviewer"] != "Codex" or review["ground_truth_used"] is not False
                    or review["checks"]["nonredundant"] is not False
                    or prior["terminal"]["telemetry"]["supervisor_terminal"]["release"]["policy_compliant"] is not True
                    or panel != selection["terminal"]["result"] or ranking != retrieval["terminal"]["result"]
                    or blocks.digest(ranking) != preservation["e2_ranking_sha256"]
                    or [row["logical_path"].removesuffix(".jpg") for row in panel["images"]] != preservation["image_order"]
                    or [row["sha256"] for row in panel["images"]] != preservation["image_sha256"]):
                raise ValueError("El rechazo, ranking o panel de Q3 divergen del expediente")
            self.refinement_handoff(session, "checkpoint_import")
            check_archived_q1_panel(source_path, panel, ranking, self.workers.photo_exclusions,
                                    minimum=self.visual_minimum, ordinary=True, require_ten=False)
            return self._prepare_persisted_question(session, panel, {
                "source_snapshot_sha256": snapshot_sha256, "source_report_sha256": report_sha256,
                "panel_sha256": blocks.digest(panel), "prior_operation_id": operation_id,
                "question_prompt_version": dq_iterative_context.ANCHORED_OBSERVER_VERSION,
            })

    @staticmethod
    def _verify_rejected_q2(source_path, session, report, rejected, root, *, regenerate):
        request = json.loads((root / "pending.json").read_bytes())["expected"]["input"]
        if not regenerate:
            decision = json.loads((root / "execution/host-decision.json").read_bytes())
            if (decision["reason_codes"] != report["q2_native"]["reason_codes"]
                    or decision["reason_codes"] != ["question:incomplete"]
                    or rejected_question_status(root / "execution", request["request_sha256"]) != "INVALID_QUESTION"
                    or report["q2_semantic_review"]["status"] != "REJECTED_INDEPENDENT"):
                raise ValueError("No se acredita el rechazo por formato de Q2")
            return source_path

        review_bytes = (root / "question-review.json").read_bytes()
        review = json.loads(review_bytes)
        previous = json.loads((source_path.parent.parent.parent / "authorization-q2.pending.json").read_bytes())
        archive = Path(previous["archive"]["snapshot"])
        if (previous["scope"]["operation_id"] != root.name
                or previous["request_sha256"] != request["request_sha256"]
                or sha256(archive.read_bytes()).hexdigest() != previous["archive"]["snapshot_sha256"]
                or session["q2_continuation"].get("question_prompt_version") is not None
                or request["request"]["observer_context_version"] != dq_iterative_context.CONCISE_OBSERVER_VERSION
                or report["q2_semantic_review"]["reason_code"] != "UNGROUNDED_VIEWPOINT"
                or report["resources"]["policy_compliant"] is not True
                or rejected["terminal"]["status"] != "SUCCEEDED"
                or rejected["terminal"]["telemetry"]["supervisor_terminal"]["release"]["policy_compliant"] is not True
                or rejected["question_review"] != {"status": "REJECTED",
                                                   "receipt_sha256": sha256(review_bytes).hexdigest()}
                or review["reviewer"] != "Codex" or review["ground_truth_used"] is not False
                or review["checks"]["nonredundant"] is not True
                or review["checks"]["same_visual_referent"] is not False):
            raise ValueError("No se acredita un único rechazo semántico de Q2 con cierre conforme")
        return archive

    def question_retrieval_hash(self, session):
        if session["round"] == 0:
            return session["checkpoint_import"]["ct2l_terminal_sha256"]
        return super().question_retrieval_hash(session)

    def execute(self, session, event, name, payload):
        if name == "question" and session.get("checkpoint_import", {}).get("kind") != ORDINARY_Q1:
            index = session["round"]
            input_hash = blocks.digest(payload)
            if not any(row["operation"]["stage"] == name and row["operation"]["round"] == index
                       for row in session["workers"]):
                self.observe_question(session, input_hash, event)
            receipt = self.root.parent / f"q{index + 1}-passive-window.json"
            proof = json.loads(receipt.read_bytes())
            if (proof["status"] != "PASS" or proof["session_id"] != session["id"]
                    or proof["round"] != index or proof["input_sha256"] != input_hash):
                raise StageStopped("PASSIVE_WINDOW_VETO", "El recibo de estabilidad diverge de la pregunta")
        return super().execute(session, event, name, payload)
