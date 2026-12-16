"""Continuación personal de un terminal de desarrollo liberado y conservado."""
from copy import deepcopy
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import re
from urllib.parse import urlsplit
from uuid import UUID

from fastapi.concurrency import run_in_threadpool
from starlette.responses import JSONResponse, Response

from src.tfg_phase0 import dialogue_text_blocks as blocks
from src.tfg_phase0.personal_text_confirmation import (
    confirm_personal_text, personal_review_offer, verified_personal_admission,
)
from src.tfg_phase0.pgx_supervisor_dispatch import bounded_file
from .dialogue_sessions import Conflict, atomic
from .dialogue_workers import StageStopped


class PersonalBranch:
    def __init__(self, *, parent_root, scope, last_stage):
        self.parent_root = Path(parent_root)
        self.scope = dict(scope)
        default_modules = {"dialogue": True, "osm": True, "vlm": True}
        self.modules = self.scope.pop("modules", default_modules)
        if (not isinstance(self.modules, dict) or self.modules.keys() != default_modules.keys()
                or any(type(v) is not bool for v in self.modules.values())):
            raise ValueError("Los módulos autorizados de la rama no son válidos.")
        self.parent = str(UUID(scope["source_session_id"]))
        self.branch = str(UUID(scope["session_id"]))
        if self.parent == self.branch:
            raise ValueError("La rama requiere un identificador público independiente.")
        self.last_stage = datetime.fromisoformat(last_stage)

    def lineage(self):
        return {"id": self.branch, "parent_id": self.parent, "manual": True, "official": False,
                "admission_statistics": False}

    def parent_bytes(self):
        return bounded_file(self.parent_root / (self.parent + ".json"), os.geteuid(), limit=32 * 1024**2)

    def matches(self, session):
        return (session["id"] == self.parent and session["mode"] == "normal" and session["source"] == "supervised"
                and session.get("interactive_modules") == self.modules
                and blocks.text_digest(session["description"]) == self.scope["original_sha256"])

    def current(self, store):
        session = store.load(self.parent)
        line = session.get("personal_branch", {})
        if (not self.matches(session) or any(line.get(k) != v for k, v in self.lineage().items())
                or sha256(self.parent_bytes()).hexdigest() != line.get("parent_checkpoint_sha256")):
            raise Conflict("El origen de la rama personal ha cambiado.")
        return session

    def verified_release(self, store, session, index):
        records = [r for r in session["workers"] if r["operation"]["stage"] == "text"
                   and r["operation"]["round"] == index]
        record, = records
        op, terminal = record["operation"], record["terminal"]
        native = terminal["telemetry"]["supervisor_terminal"]
        key = native["operation_sha256"]
        if not re.fullmatch(r"[a-f0-9]{64}", key):
            raise Conflict("La operación nativa carece de huella.")
        release_bytes = bounded_file(store.workers.lease.root / (key + ".release.json"), os.geteuid())
        release = json.loads(release_bytes)
        projected = store.workers.validate(op, terminal)
        if not (op["session_id"] == self.parent and native["operation_id"] == op["operation_id"]
                and native["stage"] == f"E{index}" and native["component"] == "qwen"
                and record["status"] == terminal["status"] == native["status"] == "SUCCEEDED"
                and terminal["released"] is True and native["ground_truth_used"] is False
                and all(native["release"].get(k) is True for k in ("verified", "policy_compliant", "cuda_released", "worker_released"))
                and sha256(release_bytes).hexdigest() == terminal["telemetry"]["dispatch_release"]["release_sha256"]
                and release["cgroup_state"] == "removed" and release["terminal_sha256"] == blocks.digest(native)
                and release["lease"]["operation_sha256"] == key and release["execution_id"] == native["process"]["execution_id"]
                and projected["raw_output"] == native["result"]["raw_output"] == session["text_admissions"][str(index)]["raw_output"]
                and projected["format_proof"] == native["result"]["format_proof"]
                and projected["producer"] == native["result"]["model"]["model_id"]):
            raise Conflict("El terminal de Qwen y la liberación de recursos deben concordar.")
        return sha256(release_bytes).hexdigest()

    def offer(self, store, session):
        if (not self.matches(session) or session["status"] != "stopped" or session.get("stop_code") != "TEXT_UNVERIFIED"
                or datetime.now(timezone.utc) >= self.last_stage):
            return None
        index = session["round"]
        if (len(session["queries"]) != index or len(session["rankings"]) != index
                or len(session["turns"]) != index or len(session["text_proposals"]) != index
                or session.get("pending") or not session.get("workers")):
            return None
        try:
            self.verified_release(store, session, index)
            record = session["workers"][-1]
            if record["operation"]["stage"] != "text" or record["operation"]["input_sha256"] != blocks.digest(store.text_payload(session)):
                return None
            offer = personal_review_offer(session, scope=self.scope)
            if offer and any("<" in unit or ">" in unit for unit in offer["units_en"]):
                return None
            return offer
        except (KeyError, TypeError, IndexError, ValueError, OSError, Conflict, StageStopped):
            return None

    def offer_view(self, offer):
        if offer is None:
            return None
        return {"round": offer["round"], "source": offer["source_es"], "original": offer["original_es"],
                "units": offer["units_en"], "raw_output": offer["raw_output"], "offer_sha256": offer["offer_sha256"],
                "source_sha256": blocks.text_digest(offer["source_es"]), "output_sha256": blocks.text_digest(offer["raw_output"])}

    def parent_view(self, store):
        with store.lock:
            parent = json.loads(self.parent_bytes())
            if not self.matches(parent):
                raise FileNotFoundError(self.parent)
            view = {"id": self.parent}
            try:
                self.current(store)
            except FileNotFoundError:
                if offer := self.offer_view(self.offer(store, parent)):
                    view["personal_review"] = offer
            else:
                view["personal_branch"] = self.lineage()
            return view

    def view(self, store):
        session = self.current(store)
        view = store.view(self.parent)
        view.update(id=self.branch, personal_branch=self.lineage(),
                    manual_reviews=[{"round": h["round"], "at": h["confirmed_at"]} for h in session["personal_review_log"]])
        if offer := self.offer_view(self.offer(store, session)):
            view["personal_review"] = offer
        return view

    def confirm(self, store, public_id, body):
        if (not isinstance(body, dict) or body.keys() != {"round", "source_sha256", "output_sha256", "offer_sha256", "confirm"}
                or body["confirm"] is not True or type(body["round"]) is not int
                or not all(isinstance(body[k], str) and re.fullmatch(r"[a-f0-9]{64}", body[k])
                           for k in ("source_sha256", "output_sha256", "offer_sha256"))):
            raise Conflict("Confirma expresamente el original y la traducción mostrados.")
        with store.lock:
            parent = self.parent_bytes()
            try:
                session = self.current(store)
            except FileNotFoundError:
                if public_id != self.parent:
                    raise
                session = json.loads(parent)
            else:
                if any(h["request"] == body and h["request_session"] == public_id for h in session["personal_review_log"]):
                    return self.view(store)
                if public_id != self.branch:
                    raise Conflict("Ya existe una rama personal para este intento.")
            offer = self.offer(store, session)
            display = self.offer_view(offer)
            if not display or any(body[k] != display[k] for k in ("round", "source_sha256", "output_sha256", "offer_sha256")):
                raise Conflict("El estado actual no acredita una falta de cobertura revisable.")
            release_sha = self.verified_release(store, session, body["round"])
            accepted = confirm_personal_text(session, {"offer_sha256": offer["offer_sha256"], "confirmed": True}, scope=self.scope)
            query = store.workers.audit(accepted["state"])
            if query["status"] != "READY_FOR_CT2L" or query["state_sha256"] != blocks.digest(accepted["state"]):
                raise Conflict("La consulta revisada excede el presupuesto o su auditoría CLIP difiere.")
            # La copia y el registro se publican juntos en el enqueue durable del store.
            before = deepcopy(session)
            snapshots = store.root.parent / "revisiones-personales"
            snapshots.mkdir(mode=0o700, exist_ok=True)
            saved = snapshots / (blocks.digest(before) + ".json")
            if saved.exists():
                if json.loads(saved.read_bytes()) != before:
                    raise Conflict("El checkpoint anterior de la rama difiere.")
            else:
                atomic(saved, before)
            session.setdefault("personal_branch",{**self.lineage(), "parent_checkpoint_sha256":sha256(parent).hexdigest()})
            session.setdefault("personal_confirmations", []).append(accepted["receipt"])
            session.setdefault("personal_review_log", []).append({
                "round": body["round"], "confirmed_at": datetime.now(timezone.utc).isoformat(),
                "request_session": public_id, "request": body, "before_sha256": blocks.digest(before),
                "release_sha256": release_sha, "receipt_sha256": blocks.digest(accepted["receipt"]),
            })
            session["text_state"] = accepted["state"]
            session["text_proposals"].append({"proposal":accepted["proposal"], "review":accepted["review"]})
            session["queries"].append(query)
            session.pop("stop_detail", None)
            if not verified_personal_admission(session, body["round"], scope=self.scope):
                raise Conflict("El estado confirmado no reproduce el recibo personal.")
            if self.parent_bytes() != parent:
                raise Conflict("El intento original cambió antes de registrar la confirmación.")
            store.enqueue(session)
            return self.view(store)

    def retrieval(self, store, session, normal):
        index = session["round"]
        if not any(row["round"] == index for row in session.get("personal_review_log", [])):
            return normal(session)
        admission = verified_personal_admission(session, index, scope=self.scope)
        if not admission:
            raise StageStopped("INVALID_TEXT", "La revisión personal no corresponde al estado.")
        release_sha = self.verified_release(store, session, index)
        log, = [h for h in session["personal_review_log"] if h["round"] == index]
        record, = [r for r in session["workers"] if r["operation"]["stage"] == "text" and r["operation"]["round"] == index]
        state, query = session["text_state"], session["queries"][index]
        interpretation = session["text_proposals"][index]
        current = state["events"][index]
        if (query["state_sha256"] != blocks.digest(state) or query["text"] != " ".join(blocks.active_units(state).values())
                or log["receipt_sha256"] != admission["receipt_sha256"] or release_sha != log["release_sha256"]
                or any(current[k] != interpretation[k] for k in ("review", "proposal"))
                or admission["admitted_units"] != [u["text"] for u in current["proposal"]["output"][0]["units"]]):
            raise StageStopped("INVALID_TEXT", "La consulta CT2L no coincide con la confirmación personal.")
        return {"query":query, "reserve_size":session["reserve_size"], "catalog_identity":session["search_area"]["catalog_identity"],
                "text_admission_sha256":blocks.digest(admission), "description_sha256":state["original"]["sha256"],
                "qwen_terminal_sha256":blocks.digest(record["terminal"]["telemetry"]["supervisor_terminal"]),
                "interpretation_sha256":blocks.digest(interpretation)}


def install_personal_api(app, branch):
    """El UDS de continuación solo sirve la rama explícita y los metadatos de su padre."""
    prefix = "/api/v1/dialogue/sessions/"
    parent_path, branch_path = prefix + branch.parent, prefix + branch.branch

    @app.middleware("http")
    async def personal_requests(request, call_next):
        path, method = request.url.path, request.method
        if path in {"/api/v1/dialogue/settings", "/api/v1/health/ready"} and method == "GET":
            return await call_next(request)
        if path != parent_path and not path.startswith(parent_path + "/") and path != branch_path and not path.startswith(branch_path + "/"):
            return Response(status_code=404)
        public_id = branch.parent if path == parent_path or path.startswith(parent_path + "/") else branch.branch
        suffix = path[len(prefix + public_id):]
        if method not in {"GET", "POST"}:
            return Response(status_code=405)
        if method == "POST":
            origin = urlsplit(request.headers.get("origin", ""))
            if (origin.scheme != "http" or origin.hostname not in {"127.0.0.1", "localhost", "::1"}
                    or origin.path or origin.netloc != request.headers.get("x-forwarded-host")
                    or request.headers.get("sec-fetch-site") != "same-origin"):
                return Response(status_code=403)
        if public_id == branch.parent and suffix not in {"", "/personal-review"}:
            return Response(status_code=404)
        headers = {"Cache-Control":"no-store"}
        store = request.app.state.dialogue.expanded
        try:
            if method == "GET" and not suffix:
                action = branch.parent_view if public_id == branch.parent else branch.view
                return JSONResponse(await run_in_threadpool(action, store), headers=headers)
            if method == "POST" and suffix == "/personal-review":
                if request.headers.get("content-type", "").split(";")[0] != "application/json":
                    return Response(status_code=415)
                content = await request.body()
                if len(content) > 1024:
                    return Response(status_code=413)
                result = await run_in_threadpool(branch.confirm, store, public_id, json.loads(content))
                return JSONResponse(result, status_code=202, headers=headers)
            if public_id != branch.branch:
                return Response(status_code=404)
            await run_in_threadpool(branch.current, store)
            allowed = (method == "GET" and (suffix == "/events" or re.fullmatch(r"/evidence/[0-2]/(?:10|[1-9])",suffix))
                       or method == "POST" and suffix in {"/answers","/finish","/cancel"})
            if not allowed:
                return Response(status_code=404)
            request.scope["path"] = parent_path + suffix
            request.scope["raw_path"] = request.scope["path"].encode("ascii")
            response = await call_next(request)
            if method == "POST" and response.status_code < 300:
                return JSONResponse(await run_in_threadpool(branch.view, store), status_code=response.status_code, headers=headers)
            return response
        except FileNotFoundError:
            return Response(status_code=404)
        except (Conflict, blocks.BlockError, StageStopped, ValueError, OSError):
            return JSONResponse({"error":{"code":"PERSONAL_REVIEW_UNAVAILABLE","message":"No se pudo validar la revisión personal, sus recibos o el estado actual."}},
                                status_code=409, headers=headers)
