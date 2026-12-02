"""Sesiones DialogueVPR persistentes; la inferencia se delega a un ejecutor explícito."""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import re
from typing import Any, Mapping, Protocol
import uuid


def canonical(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def atomic_write(path: Path, document: Mapping[str, Any]) -> None:
    payload = canonical(document) + b"\n"
    temporary = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    with temporary.open("xb") as stream:
        stream.write(payload); stream.flush(); os.fsync(stream.fileno())
    os.replace(temporary, path)


class DialogueExecutor(Protocol):
    def start(self, *, query_id: str, description: str, session_root: Path) -> Mapping[str, Any]: ...
    def answer(self, *, state: Mapping[str, Any], answer: str, answer_kind: str, session_root: Path) -> Mapping[str, Any]: ...


class DialogueUnavailable(RuntimeError): pass
class DialogueConflict(ValueError): pass


class DialogueSessionService:
    ADAPTIVE_POLICIES={
        'post-final-answer-retrieval-v1':{'authorization_contract':'atlas-dialogue-adaptive-authorization-v1','session_contract':'atlas-dialogue-session-v2','public_contract':'atlas-dialogue-session-public-v2','policy_file':'interactive_dialogue_adaptive.json'},
        'post-final-answer-retrieval-v3':{'authorization_contract':'atlas-dialogue-adaptive-authorization-v2','session_contract':'atlas-dialogue-session-v3','public_contract':'atlas-dialogue-session-public-v3','policy_file':'interactive_dialogue_adaptive_v3.json'},
    }
    def __init__(self, *, cohort_path: Path | None, session_root: Path | None, image_root: Path | None, executor: DialogueExecutor | None, adaptive_executor: DialogueExecutor | None = None, adaptive_executor_v3: DialogueExecutor | None = None, completed_query_ids: tuple[str, ...] = ("H26",), authorization_path: Path | None = None, adaptive_authorization_file: str = "dialogue_adaptive_experiment_authorization.request.json", adaptive_authorization_pattern: str | None = None, adaptive_enabled: bool = True):
        self.session_root = session_root
        self.image_root = image_root
        self.executor = executor
        self.adaptive_executor = adaptive_executor
        self.adaptive_executors={'post-final-answer-retrieval-v1':adaptive_executor,'post-final-answer-retrieval-v3':adaptive_executor_v3}
        self.adaptive_enabled=adaptive_enabled
        self.authorization_path = authorization_path
        if not re.fullmatch(r"dialogue_adaptive_[a-z0-9_]+\.request\.json",adaptive_authorization_file):raise ValueError("nombre de autorización adaptativa inválido")
        self.adaptive_authorization_file=adaptive_authorization_file
        if adaptive_authorization_pattern is not None and not re.fullmatch(r"dialogue_adaptive_[a-z0-9_*]+\.request\.json",adaptive_authorization_pattern):raise ValueError("patrón de autorización adaptativa inválido")
        self.adaptive_authorization_pattern=adaptive_authorization_pattern
        self.completed = set(completed_query_ids)
        self.queries: dict[str, dict[str, Any]] = {}
        if cohort_path is not None and cohort_path.is_file():
            cohort = json.loads(cohort_path.read_text(encoding="utf-8"))
            if cohort.get("contract_version") != "dialogue-development-cohort-v1": raise ValueError("cohorte DialogueVPR incompatible")
            self.cohort_id = cohort["cohort_id"]
            self.cohort_sha256 = sha256_file(cohort_path)
            self.queries = {row["query_id"]: row for row in cohort["queries"]}
        else:
            self.cohort_id = None
            self.cohort_sha256 = None
        if self.session_root is not None: self.session_root.mkdir(parents=True, exist_ok=True)

    @property
    def available(self) -> bool:
        return bool(self.queries and self.session_root and self.image_root and self.executor)

    def _session_for_query(self, query_id: str) -> dict[str, Any] | None:
        if self.session_root is None: return None
        matches=[]
        for path in self.session_root.glob('dialogue-*/session.json'):
            try: document=json.loads(path.read_text(encoding='utf-8'))
            except (OSError,json.JSONDecodeError): continue
            if document.get('mode')=='official' and document.get('query_id')==query_id: matches.append(document)
        if len(matches)>1: raise DialogueConflict(f"más de una sesión oficial persistida para {query_id}")
        return matches[0] if matches else None

    def _authorization_file(self, query_id: str) -> Path | None:
        if self.authorization_path is None: return None
        if self.authorization_path.is_file(): return self.authorization_path
        if self.authorization_path.is_dir():
            path=self.authorization_path/f"dialogue_{query_id.casefold()}_session_authorization.request.json"
            return path if path.is_file() else None
        return None

    def _authorization_status(self, query_id: str, session: Mapping[str,Any] | None) -> str:
        if session is not None: return 'consumed'
        path=self._authorization_file(query_id)
        if path is None:return 'missing'
        try: document=json.loads(path.read_text(encoding='utf-8'))
        except (OSError,json.JSONDecodeError):return 'invalid'
        return 'authorized' if document.get('status')=='OPERATOR_AUTHORIZED' and document.get('approved') is True else 'pending'

    def _adaptive_authorizations(self) -> dict[str,tuple[Path,dict[str,Any]]]:
        if self.authorization_path is None or not self.authorization_path.is_dir():return {}
        paths=sorted(self.authorization_path.glob(self.adaptive_authorization_pattern)) if self.adaptive_authorization_pattern else [self.authorization_path/self.adaptive_authorization_file]
        indexed={}
        for path in paths:
            if not path.is_file():continue
            try:document=json.loads(path.read_text(encoding='utf-8'))
            except (OSError,json.JSONDecodeError):continue
            query_id=document.get('experimental_query_id')
            if not isinstance(query_id,str) or not query_id.startswith('X-'):continue
            if query_id in indexed:raise DialogueConflict(f"más de una autorización adaptativa para {query_id}")
            indexed[query_id]=(path,document)
        return indexed

    def _adaptive_session_for_authorization(self, authorization_id: str) -> dict[str,Any] | None:
        if self.session_root is None:return None
        matches=[]
        for path in self.session_root.glob('dialogue-*/session.json'):
            try:document=json.loads(path.read_text(encoding='utf-8'))
            except (OSError,json.JSONDecodeError):continue
            if document.get('authorization',{}).get('authorization_id')==authorization_id:matches.append(document)
        if len(matches)>1:raise DialogueConflict(f"más de una sesión para autorización {authorization_id}")
        return matches[0] if matches else None

    def _adaptive_catalogue_row(self,path:Path,auth:Mapping[str,Any])->dict[str,Any]:
        status='pending';plan={};source_id=auth.get('source_query_id');image_available=False;consumed=None
        try:
            plan_path=self.authorization_path/auth.get('plan_file','');plan=json.loads(plan_path.read_text()) if plan_path.is_file() else {}
            image_path=(self.image_root/auth.get('reference_image_filename','')).resolve() if self.image_root else None
            image_available=bool(image_path and self.image_root.resolve() in image_path.parents and image_path.is_file() and sha256_file(image_path)==auth.get('reference_image_sha256'))
            consumed=self._adaptive_session_for_authorization(str(auth.get('authorization_id','')))
            if consumed:status='consumed'
            elif auth.get('status')=='OPERATOR_AUTHORIZED' and auth.get('approved') is True:
                policy_id=auth.get('policy_id');spec=self.ADAPTIVE_POLICIES.get(policy_id);executor=self.adaptive_executors.get(policy_id);required={"contract_version":spec['authorization_contract'] if spec else None,"policy_id":policy_id,"maximum_questions":3,"maximum_qwen_calls":4,"maximum_ct2l_calls":4,"automatic_retries":0,"memory_policy":"stable-swap-v2","ground_truth_permitted":False,"vlm_permitted":False,"h38_h61_permitted":False,"reference_image_role":"human_observation_only","reference_image_for_inference":False};expected={**getattr(executor,'identity',{}),'policy_sha256':sha256_file(Path(__file__).resolve().parents[2]/'config'/spec['policy_file']) if spec else None}
                status='authorized' if spec and executor and image_available and plan_path.is_file() and sha256_file(plan_path)==auth.get('plan_sha256') and hashlib.sha256(plan.get('description_es','').encode()).hexdigest()==auth.get('description_sha256') and all(auth.get(k)==v for k,v in required.items()) and all(auth.get(k)==v for k,v in expected.items()) else 'invalid'
        except (OSError,json.JSONDecodeError,TypeError):status='invalid'
        return {"experimental_query_id":auth.get('experimental_query_id'),"source_query_id":source_id,"policy_id":auth.get('policy_id'),"policy_label":"Adaptativa v3 · remediación P0" if auth.get('policy_id')=='post-final-answer-retrieval-v3' else "Adaptativa v2","authorization_contract":auth.get('contract_version'),"description_es":plan.get('description_es'),"description_sha256":auth.get('description_sha256'),"reference_image_filename":auth.get('reference_image_filename'),"image_available":image_available,"authorization_status":status,"session_status":consumed.get('status') if consumed else None,"stop_reason":consumed.get('stop_reason') if consumed else None,"authorization_file":path.name}

    def catalogue(self) -> dict[str, Any]:
        queries=[]
        for qid,row in self.queries.items():
            session=self._session_for_query(qid);completed=qid in self.completed or bool(session and session.get('status')=='completed')
            queries.append({"query_id":qid,"description_es":row["description_es"],"description_sha256":row["description_sha256"],"image_available":self.image_path(qid, required=False) is not None,"completed":completed,"session_status":session.get('status') if session else None,"stop_reason":session.get('stop_reason') if session else None,"authorization_status":self._authorization_status(qid,session)})
        adaptive_rows=[self._adaptive_catalogue_row(path,auth) for path,auth in self._adaptive_authorizations().values()] if self.adaptive_enabled else []
        legacy=adaptive_rows[0] if len(adaptive_rows)==1 else {}
        return {"schema_version":"1.0","contract_version":"atlas-dialogue-catalogue-v2","cohort_id":self.cohort_id,"available":self.available,"adaptive_policy":{"policy_id":legacy.get('policy_id','post-final-answer-retrieval-v1'),"authorization_status":legacy.get('authorization_status','missing'),"maximum_questions":3,"maximum_qwen_calls":4,"maximum_ct2l_calls":4,**legacy},"adaptive_sessions":adaptive_rows,"queries":queries}

    def image_path(self, query_id: str, *, required: bool = True) -> Path | None:
        row = self.queries.get(query_id)
        if row is None or self.image_root is None:
            if required: raise DialogueConflict("consulta o raíz de imágenes ausente")
            return None
        path = (self.image_root / Path(row["reference_image"]["logical_path"]).name).resolve()
        if self.image_root.resolve() not in path.parents or not path.is_file() or sha256_file(path) != row["reference_image"]["sha256"]:
            if required: raise DialogueConflict("imagen original ausente o hash divergente")
            return None
        return path

    def _session_path(self, session_id: str) -> Path:
        if not re.fullmatch(r"dialogue-[0-9a-f-]{36}", session_id) or self.session_root is None: raise DialogueConflict("session_id inválido")
        return self.session_root / session_id / "session.json"

    def _persist(self, document: dict[str, Any]) -> dict[str, Any]:
        if document.get('policy_id') in self.ADAPTIVE_POLICIES:self._validate_adaptive_rankings(document.get('state',{}))
        document["updated_at_utc"] = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
        payload = {key:value for key,value in document.items() if key != "session_sha256"}
        document["session_sha256"] = sha256_bytes(canonical(payload))
        root = self._session_path(document["session_id"]).parent; root.mkdir(parents=True, exist_ok=True)
        atomic_write(root / "session.json", document)
        return document

    def _validate_adaptive_rankings(self,state:Mapping[str,Any])->None:
        universe=None
        for round_document in state.get('rounds',[]):
            ranking=round_document.get('ranking',{});rows=ranking.get('results',[])
            if len(rows)!=253:raise DialogueConflict('ranking adaptativo no exhaustivo')
            ids=[row.get('candidate_id') for row in rows];ranks=[row.get('rank') for row in rows];scores=[row.get('cosine_similarity') for row in rows]
            if len(set(ids))!=253 or ranks!=list(range(1,254)) or not all(isinstance(x,(int,float)) and math.isfinite(x) for x in scores) or any(scores[i]<scores[i+1] for i in range(252)):raise DialogueConflict('ranking adaptativo inválido')
            if universe is None:universe=set(ids)
            elif set(ids)!=universe:raise DialogueConflict('universo adaptativo divergente')
            if round_document.get('ranking_sha256')!=sha256_bytes(canonical(ranking)):raise DialogueConflict('hash de ranking adaptativo divergente')

    def start(self, *, mode: str, query_id: str, description: str, policy_id: str = "legacy-official-v1") -> dict[str, Any]:
        adaptive=policy_id in self.ADAPTIVE_POLICIES;executor=self.adaptive_executors.get(policy_id) if adaptive else self.executor
        if adaptive and not self.adaptive_enabled:raise DialogueUnavailable('DialogueVPR adaptativo cerrado por decisión metodológica')
        if executor is None: raise DialogueUnavailable("runtime DialogueVPR no configurado")
        if adaptive and mode!="exploratory":raise DialogueConflict("la política adaptativa solo admite sesiones exploratorias")
        if not adaptive and mode=="exploratory":raise DialogueUnavailable("las sesiones exploratorias requieren política y autorización experimental")
        if mode == "official":
            row = self.queries.get(query_id)
            if row is None: raise DialogueConflict("HXX no pertenece a la cohorte")
            if query_id in self.completed or self._session_for_query(query_id) is not None: raise DialogueConflict("HXX ya tiene una sesión oficial persistida")
            if hashlib.sha256(description.encode()).hexdigest() != row["description_sha256"] or description != row["description_es"]: raise DialogueConflict("la descripción no coincide exactamente con la original congelada")
            image = self.image_path(query_id)
            image_record = {"sha256":sha256_file(image),"filename":image.name}
        else:
            if not query_id.startswith("X-"): raise DialogueConflict("las consultas exploratorias deben usar prefijo X-")
            image_record = None
            if adaptive and self.image_root:
                entry=self._adaptive_authorizations().get(query_id)
                if entry:
                    _,adaptive_auth=entry;filename=adaptive_auth.get('reference_image_filename');image=(self.image_root/filename).resolve() if filename else None
                    if image and self.image_root.resolve() in image.parents and image.is_file() and sha256_file(image)==adaptive_auth.get('reference_image_sha256'):
                        image_record={"sha256":sha256_file(image),"filename":image.name,"source_query_id":adaptive_auth.get('source_query_id'),"role":"human_observation_only","available_to_inference":False}
        session_id = f"dialogue-{uuid.uuid4()}"; root = self._session_path(session_id).parent
        authorization = self._authorization(query_id=query_id, session_id=session_id,policy_id=policy_id,description=description,executor=executor)
        document = {"schema_version":"1.0","contract_version":self.ADAPTIVE_POLICIES[policy_id]['session_contract'] if adaptive else "atlas-dialogue-session-v1","session_id":session_id,"mode":mode,"policy_id":policy_id,"cohort_id":self.cohort_id if mode=="official" else None,"query_id":query_id,"description_es":description,"description_sha256":hashlib.sha256(description.encode()).hexdigest(),"image":image_record,"authorization":authorization,"status":"running","stop_reason":None,"state":{"status":"running","turns":[],"rounds":[],"claims":[],"answers":[]},"answers":[],"created_at_utc":datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")}
        self._persist(document)
        try:
            state = dict(executor.start(query_id=query_id, description=description, session_root=root))
        except Exception as error:
            document["status"]="failed"; document["stop_reason"]="runtime_error_no_retry"; document["failure"]={"stage":"start","error_type":type(error).__name__}; self._persist(document)
            raise
        document["state"]=state; document["status"]=state["status"]; document["stop_reason"]=state.get("stop_reason")
        return self._persist(document)

    def _authorization(self, *, query_id: str, session_id: str, policy_id: str="legacy-official-v1", description: str="", executor=None) -> dict[str, Any]:
        if policy_id in self.ADAPTIVE_POLICIES:
            entry=self._adaptive_authorizations().get(query_id)
            if entry is None:raise DialogueUnavailable("autorización experimental adaptativa ausente")
            path,document=entry;spec=self.ADAPTIVE_POLICIES[policy_id];required={"contract_version":spec['authorization_contract'],"status":"OPERATOR_AUTHORIZED","approved":True,"policy_id":policy_id,"maximum_questions":3,"maximum_qwen_calls":4,"maximum_ct2l_calls":4,"automatic_retries":0,"memory_policy":"stable-swap-v2","ground_truth_permitted":False,"vlm_permitted":False,"h38_h61_permitted":False,"experimental_query_id":query_id,"description_sha256":hashlib.sha256(description.encode()).hexdigest(),"reference_image_role":"human_observation_only","reference_image_for_inference":False}
            if any(document.get(k)!=v for k,v in required.items()):raise DialogueUnavailable("autorización experimental adaptativa incompatible")
            plan_path=self.authorization_path/document.get('plan_file','');image_path=(self.image_root/document.get('reference_image_filename','')).resolve() if self.image_root else None;identity=getattr(executor,'identity',{});expected={**identity,"policy_sha256":sha256_file(Path(__file__).resolve().parents[2]/'config'/spec['policy_file']),"plan_sha256":sha256_file(plan_path) if plan_path.is_file() else None,"reference_image_sha256":sha256_file(image_path) if image_path and image_path.is_file() and self.image_root.resolve() in image_path.parents else None}
            if any(document.get(k)!=v for k,v in expected.items()):raise DialogueUnavailable("hashes adaptativos divergentes")
            try:plan=json.loads(plan_path.read_text(encoding='utf-8'))
            except (OSError,json.JSONDecodeError):raise DialogueUnavailable("plan adaptativo inválido")
            if plan.get('experimental_query_id')!=query_id or plan.get('policy_id')!=policy_id or plan.get('description_es')!=description or hashlib.sha256(plan.get('description_es','').encode()).hexdigest()!=document['description_sha256']:raise DialogueUnavailable("binding del plan adaptativo divergente")
            if self.session_root is not None:
                for session_path in self.session_root.glob('dialogue-*/session.json'):
                    try: used=json.loads(session_path.read_text()).get('authorization',{}).get('authorization_id')
                    except (OSError,json.JSONDecodeError): continue
                    if used==document['authorization_id']:raise DialogueUnavailable("autorización experimental ya consumida")
            return {"authorization_id":document["authorization_id"],"authorization_sha256":sha256_file(path),"authorization_file":path.name,"plan_sha256":document["plan_sha256"],"session_id":session_id,"consumed":True,"reusable_for_other_session":False}
        authorization_file=self._authorization_file(query_id)
        if authorization_file is None: raise DialogueUnavailable("autorización de sesión DialogueVPR ausente")
        document=json.loads(authorization_file.read_text(encoding="utf-8"))
        required={"contract_version":"atlas-dialogue-session-authorization-v1","status":"OPERATOR_AUTHORIZED","approved":True,"query_id":query_id,"maximum_questions":3,"maximum_qwen_loads":3,"maximum_qwen_calls":3,"maximum_ct2l_loads":3,"maximum_ct2l_calls":3,"automatic_retries":0,"memory_policy":"stable-swap-v2","network_permitted":False,"ground_truth_permitted":False,"references_permitted":False,"vlm_permitted":False,"h38_h61_permitted":False}
        if any(document.get(key)!=value for key,value in required.items()): raise DialogueUnavailable("autorización de sesión incompatible")
        query=self.queries.get(query_id);identity=getattr(executor or self.executor,'identity',{})
        expected={"cohort_sha256":self.cohort_sha256,"description_sha256":query.get('description_sha256') if query else None,"reference_image_sha256":query.get('reference_image',{}).get('sha256') if query else None,**identity}
        if any(document.get(key)!=value for key,value in expected.items()): raise DialogueUnavailable("hashes de autorización de sesión divergentes")
        if self.session_root is not None:
            for path in self.session_root.glob('dialogue-*/session.json'):
                try: used=json.loads(path.read_text()).get('authorization',{}).get('authorization_id')
                except (OSError,json.JSONDecodeError): continue
                if used==document['authorization_id']: raise DialogueUnavailable("autorización de sesión ya consumida")
        return {"authorization_id":document["authorization_id"],"authorization_sha256":sha256_file(authorization_file),"authorization_file":authorization_file.name,"session_id":session_id,"consumed":True,"reusable_for_other_session":False}

    def load(self, session_id: str) -> dict[str, Any]:
        path = self._session_path(session_id)
        if not path.is_file(): raise DialogueConflict("sesión no encontrada")
        return json.loads(path.read_text(encoding="utf-8"))

    def answer(self, *, session_id: str, answer: str, answer_kind: str) -> dict[str, Any]:
        document = self.load(session_id);executor=self.adaptive_executors.get(document.get('policy_id')) if document.get('policy_id') in self.ADAPTIVE_POLICIES else self.executor
        if executor is None: raise DialogueUnavailable("runtime DialogueVPR no configurado")
        if document["status"] != "awaiting_answer": raise DialogueConflict("la sesión no espera respuesta")
        answer_record={"turn_index":len(document["answers"])+1,"literal":answer,"sha256":hashlib.sha256(answer.encode()).hexdigest(),"answer_kind":answer_kind,"human_attested":True,"external_context_used":False}
        document["answers"].append(answer_record); document["status"]="running"; self._persist(document)
        try:
            state = dict(executor.answer(state=document["state"], answer=answer, answer_kind=answer_kind, session_root=self._session_path(session_id).parent))
        except Exception as error:
            document["status"]="failed"; document["stop_reason"]="runtime_error_no_retry"; document["failure"]={"stage":"answer","turn_index":answer_record["turn_index"],"error_type":type(error).__name__}; self._persist(document)
            raise
        document["state"] = state; document["status"] = state["status"]; document["stop_reason"] = state.get("stop_reason")
        return self._persist(document)

    def public(self, document: Mapping[str, Any]) -> dict[str, Any]:
        state = document["state"]; turns = state.get("turns", []); current = turns[-1] if document["status"] == "awaiting_answer" and turns else None
        question=None if current is None else {"turn_index":current["index"],"question":current["question"]["question"],"question_sha256":current["question"]["question_sha256"],"intent_family":current["question"]["feature"],"question_type":current["question"].get("question_type","closed_presence"),"intent_key":current["question"].get("intent_key")};image_query=document.get('image',{}).get('source_query_id',document['query_id']) if document.get('image') else None;policy_id=document.get('policy_id','legacy-official-v1');return {"schema_version":"1.0","contract_version":self.ADAPTIVE_POLICIES[policy_id]['public_contract'] if policy_id in self.ADAPTIVE_POLICIES else "atlas-dialogue-session-public-v1","session_id":document["session_id"],"mode":document["mode"],"policy_id":policy_id,"query_id":document["query_id"],"description_es":document["description_es"],"description_sha256":document["description_sha256"],"image_url":f"/api/v1/dialogue/queries/{image_query}/image" if image_query else None,"status":document["status"],"stop_reason":document.get("stop_reason"),"turn_count":len(turns),"answer_count":len(document["answers"]),"current_question":question,"session_sha256":document["session_sha256"]}
