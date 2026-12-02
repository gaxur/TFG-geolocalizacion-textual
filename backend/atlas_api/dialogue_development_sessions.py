"""Estación development aislada: persiste respuestas y expone checkpoints sin inferencia."""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import uuid
from typing import Any, Mapping

from .dialogue_sessions import canonical, sha256_file


class DevelopmentDialogueError(ValueError):
    pass


def utcnow() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def digest(value: Any) -> str:
    return hashlib.sha256(canonical(value)).hexdigest()


def atomic(path: Path, document: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f".{path.name}.{uuid.uuid4().hex}.tmp")
    try:
        with temporary.open("xb") as stream:
            stream.write(canonical(document) + b"\n"); stream.flush(); os.fsync(stream.fileno())
        os.replace(temporary, path)
        descriptor = os.open(path.parent, os.O_RDONLY); os.fsync(descriptor); os.close(descriptor)
    finally:
        temporary.unlink(missing_ok=True)


def validate_ranking(ranking: Mapping[str, Any]) -> None:
    rows = ranking.get("results", [])
    if len(rows) != 253 or [row.get("rank") for row in rows] != list(range(1, 254)) or len({row.get("candidate_id") for row in rows}) != 253:
        raise DevelopmentDialogueError("ranking development no contiene universo 253")
    scores = [row.get("cosine_similarity") for row in rows]
    if any(not isinstance(value, (int, float)) for value in scores) or any(scores[index] < scores[index + 1] for index in range(252)):
        raise DevelopmentDialogueError("scores development inválidos")


class DevelopmentDialogueSessionService:
    """No ejecuta Qwen/CT2L; importa checkpoints y captura respuestas cegadas."""

    QUERY_IDS = ("H26", "H27", "H28", "H29", "H31", "H33", "H36", "H37")

    def __init__(self, *, cohort_path: Path, session_root: Path, enabled: bool = False):
        self.enabled = enabled
        self.session_root = session_root
        self.session_root.mkdir(parents=True, exist_ok=True)
        cohort = json.loads(cohort_path.read_text())
        query_rows = cohort.get("queries")
        if cohort.get("contract_version") not in {"dialogue-development-cohort-v1", "dialogue-development-cohort-selection-v1"}:
            raise DevelopmentDialogueError("cohorte development incompatible")
        if query_rows is None:
            query_rows = [{"query_id": query_id, "description_es": None, "description_sha256": None, "scene_stratum": cohort["scene_strata"][query_id]} for query_id in cohort["selected_query_ids"]]
        self.queries = {row["query_id"]: row for row in query_rows}
        if tuple(self.queries) != self.QUERY_IDS:
            raise DevelopmentDialogueError("cohorte development no es H26-H37 congelada")
        self.cohort_id = cohort.get("cohort_id")
        self.cohort_sha256 = sha256_file(cohort_path)

    @property
    def available(self) -> bool:
        return self.enabled

    def _path(self, session_id: str) -> Path:
        if not re.fullmatch(r"dialogue-development-[0-9a-f-]{36}", session_id):
            raise DevelopmentDialogueError("session_id development inválido")
        return self.session_root / session_id / "session.json"

    def _persist(self, document: dict[str, Any]) -> dict[str, Any]:
        document["updated_at_utc"] = utcnow()
        document["session_sha256"] = digest({key: value for key, value in document.items() if key != "session_sha256"})
        atomic(self._path(document["session_id"]), document)
        return document

    def load(self, session_id: str) -> dict[str, Any]:
        path = self._path(session_id)
        if not path.is_file():
            raise DevelopmentDialogueError("sesión development no encontrada")
        document = json.loads(path.read_text())
        expected = digest({key: value for key, value in document.items() if key != "session_sha256"})
        if expected != document.get("session_sha256"):
            raise DevelopmentDialogueError("sesión development corrupta")
        for snapshot in document.get("stage_snapshots", []):
            validate_ranking(snapshot["ranking"])
            if digest(snapshot["ranking"]) != snapshot["ranking_sha256"]:
                raise DevelopmentDialogueError("ranking development corrupto")
        return document

    def _sessions(self, query_id: str | None = None) -> list[dict[str, Any]]:
        rows = []
        for path in sorted(self.session_root.glob("dialogue-development-*/session.json")):
            try: document = self.load(path.parent.name)
            except Exception: continue
            if query_id is None or document["query_id"] == query_id: rows.append(document)
        return rows

    def catalogue(self) -> dict[str, Any]:
        sessions = self._sessions()
        latest = {query_id: next((row for row in reversed(sessions) if row["query_id"] == query_id), None) for query_id in self.QUERY_IDS}
        return {"schema_version":"1.0","contract_version":"atlas-dialogue-development-catalogue-v1","available":self.available,"cohort_id":self.cohort_id,"cohort_sha256":self.cohort_sha256,"queries":[{"query_id":query_id,"scene_stratum":self.queries[query_id].get("scene_stratum"),"description_es":self.queries[query_id].get("description_es"),"description_sha256":self.queries[query_id].get("description_sha256"),"session_id":latest[query_id]["session_id"] if latest[query_id] else None,"status":latest[query_id]["status"] if latest[query_id] else "not_started","complete":latest[query_id]["status"]=="completed" if latest[query_id] else False} for query_id in self.QUERY_IDS]}

    def prepare(self, query_id: str) -> dict[str, Any]:
        if not self.enabled: raise DevelopmentDialogueError("estación development deshabilitada")
        if query_id not in self.queries: raise DevelopmentDialogueError("consulta fuera de cohorte")
        existing = self._sessions(query_id)
        if existing: return existing[-1]
        query = self.queries[query_id]
        document = {"schema_version":"1.0","contract_version":"atlas-dialogue-development-session-v1","session_id":f"dialogue-development-{uuid.uuid4()}","cohort_id":self.cohort_id,"cohort_sha256":self.cohort_sha256,"query_id":query_id,"description_es":query.get("description_es"),"description_sha256":query.get("description_sha256"),"status":"prepared_pending_authorized_transition","stop_reason":None,"turns":[],"stage_snapshots":[],"current_question":None,"pending_answer":None,"arms":{},"inference_calls":0,"automatic_retries":0,"references_opened":False,"h38_h61_opened":False,"created_at_utc":utcnow()}
        return self._persist(document)

    def import_checkpoint(self, session_id: str, checkpoint: Mapping[str, Any], *, checkpoint_sha256: str) -> dict[str, Any]:
        document = self.load(session_id)
        if digest(checkpoint) != checkpoint_sha256: raise DevelopmentDialogueError("checkpoint hash divergente")
        if checkpoint.get("query_id") != document["query_id"] or checkpoint.get("rankings_frozen_before_reference_access") is not True:
            raise DevelopmentDialogueError("checkpoint no corresponde o abrió referencias")
        turns=[]
        for turn in checkpoint.get("turns", []):
            question=turn["question"];answer=turn.get("answer")
            turns.append({"index":turn["index"],"question":question["question"],"question_id":question.get("intent_id"),"question_sha256":question["question_sha256"],"answer_literal":answer.get("literal") if answer else None,"answer_sha256":answer.get("sha256") if answer else None})
        snapshots=[]
        for round_row in checkpoint.get("rounds", []):
            ranking=round_row["ranking"];validate_ranking(ranking);snapshots.append({"stage":f"E{round_row['round']}","arm":"A3","ranking":ranking,"ranking_sha256":digest(ranking),"historical":True})
        current = turns[-1] if checkpoint.get("status") == "awaiting_answer" and turns and turns[-1]["answer_literal"] is None else None
        document.update(turns=turns,stage_snapshots=snapshots,current_question=None if current is None else {"turn_index":current["index"],"question_id":current["question_id"],"question":current["question"],"question_sha256":current["question_sha256"]},status="waiting_user" if current else checkpoint.get("status","prepared_pending_authorized_transition"),stop_reason=checkpoint.get("stop_reason"),checkpoint_sha256=checkpoint_sha256)
        return self._persist(document)

    def import_arm_bundle(self, session_id: str, bundle: Mapping[str, Any], *, bundle_sha256: str) -> dict[str, Any]:
        document = self.load(session_id)
        if digest(bundle) != bundle_sha256 or bundle.get("contract_version") != "dq-dev1-paired-arm-bundle-v1" or bundle.get("query_id") != document["query_id"] or bundle.get("rankings_frozen_before_reference_access") is not True:
            raise DevelopmentDialogueError("bundle de brazos inválido")
        if set(bundle.get("arms", {})) != {"A0", "A1", "A2", "A3"}:
            raise DevelopmentDialogueError("bundle no contiene A0-A3")
        universe = None; imported=[]; public_arms={}
        for arm in ("A0", "A1", "A2", "A3"):
            rounds=bundle["arms"][arm];public_arms[arm]=[]
            for row in rounds:
                ranking=row["ranking"];validate_ranking(ranking);ids={item["candidate_id"] for item in ranking["results"]}
                if universe is None:universe=ids
                if ids!=universe or digest(ranking)!=row["ranking_sha256"]:raise DevelopmentDialogueError("universo/hash de brazo divergente")
                imported.append({"stage":f"{arm}:{row['stage']}","round_stage":row["stage"],"arm":arm,"ranking":ranking,"ranking_sha256":row["ranking_sha256"],"historical":row.get("historical",False),"reconstructed":row.get("reconstructed",False)})
                public_arms[arm].append({"stage":row["stage"],"ranking_sha256":row["ranking_sha256"],"historical":row.get("historical",False),"reconstructed":row.get("reconstructed",False)})
        document["arms"]=public_arms;document["stage_snapshots"]=[row for row in document["stage_snapshots"] if row.get("arm")=="A3" and row.get("historical")]+imported;document["arm_bundle_sha256"]=bundle_sha256
        return self._persist(document)

    def submit_answer(self, session_id: str, *, turn_index: int, question_sha256: str, answer_literal: str, operation_id: str) -> dict[str, Any]:
        document=self.load(session_id);current=document.get("current_question")
        if not answer_literal.strip() or len(answer_literal)>1200:raise DevelopmentDialogueError("respuesta inválida")
        operation_sha=hashlib.sha256(operation_id.encode()).hexdigest();existing=document.get("answer_operation")
        body_sha=digest({"turn_index":turn_index,"question_sha256":question_sha256,"answer_literal":answer_literal})
        if existing:
            if existing!={"operation_sha256":operation_sha,"body_sha256":body_sha}:raise DevelopmentDialogueError("operación de respuesta reutilizada con otro cuerpo")
            return document
        if document["status"]!="waiting_user" or not current:raise DevelopmentDialogueError("sesión no espera respuesta")
        if turn_index!=current["turn_index"] or question_sha256!=current["question_sha256"]:raise DevelopmentDialogueError("respuesta ligada a otra pregunta")
        document["pending_answer"]={"turn_index":turn_index,"question_sha256":question_sha256,"literal":answer_literal,"sha256":hashlib.sha256(answer_literal.encode()).hexdigest(),"human_attested":True,"external_context_used":False,"submitted_at_utc":utcnow()};document["answer_operation"]={"operation_sha256":operation_sha,"body_sha256":body_sha};document["status"]="answer_submitted_pending_authorized_transition"
        return self._persist(document)

    def public(self, document: Mapping[str, Any], *, operator_view: bool = True) -> dict[str, Any]:
        snapshots=[]
        if operator_view:
            snapshots=[{"stage":row["stage"],"round_stage":row.get("round_stage",row["stage"]),"arm":row["arm"],"ranking_sha256":row["ranking_sha256"],"gallery_id":row["ranking"].get("gallery_id"),"candidate_count":len(row["ranking"]["results"]),"results":row["ranking"]["results"][:10],"historical":row.get("historical",False),"reconstructed":row.get("reconstructed",False)} for row in document["stage_snapshots"]]
        return {"schema_version":"1.0","contract_version":"atlas-dialogue-development-session-public-v1","session_id":document["session_id"],"policy_id":"atlas-dialogue-development-v1","query_id":document["query_id"],"description_es":document["description_es"],"description_sha256":document["description_sha256"],"status":document["status"],"stop_reason":document.get("stop_reason"),"turns":document["turns"],"current_question":document.get("current_question"),"stage_snapshots":snapshots,"arms":document["arms"],"pending_answer":document.get("pending_answer") is not None,"inference_calls":document["inference_calls"],"automatic_retries":document["automatic_retries"],"references_opened":document["references_opened"],"session_sha256":document["session_sha256"],"updated_at_utc":document["updated_at_utc"]}
