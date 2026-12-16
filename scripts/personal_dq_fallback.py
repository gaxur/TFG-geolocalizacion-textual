"""Respaldo de desarrollo con conciliación del despacho o veto anterior al claim."""
from datetime import datetime, timezone
import json
from pathlib import Path
import re
from time import monotonic


BLOCKED = {"STOPPED_MEMORY", "GB10_UNSAFE", "TIMED_OUT", "FAILED"}


def reconcile_after_veto(slot, worker, lease, digest):
    """Exige la salida del proceso. Un veto sin carga puede carecer de ACK de modelo."""
    native = worker["terminal"]["telemetry"]["supervisor_terminal"]
    key = native["operation_sha256"]
    if not re.fullmatch(r"[a-f0-9]{64}", key):
        raise ValueError("Identidad del veto inválida")
    path = slot / "native-state" / key / "decision.json"
    decision = json.loads(path.read_bytes())
    post, process = decision["postflight"], native["process"]
    execution = json.loads((lease.root / f"{key}.execution.json").read_bytes())
    if (decision["terminal"] != native or digest(post) != native["evidence"]["postflight_sha256"]
            or native.get("result") is not None or post["process"] != process
            or process["execution_id"] != execution["execution_id"] or process["terminated"] is not True
            or process["running"] is not False or process["restarting"] is not False
            or process["oom_killed"] is not False or post["exclusive_lease_verified"] is not True
            or post["lease_operation_sha256"] != key or post["cuda_pids"] != []
            or post["host_snapshot"]["foreign_cuda_processes"] != [] or native["release"]["cuda_released"] is not True):
        raise ValueError("Falta cierre del proceso GB10")
    # StageLease puede cerrar con un segundo postflight después de salir
    # el worker. El terminal mantiene la huella inicial en ambos casos.
    recovery = path.with_name("recovery-release.json")
    release_path = lease.root / f"{key}.release.json"
    if (path.resolve(strict=True) != path or release_path.resolve(strict=True) != release_path
            or recovery.is_symlink()):
        raise ValueError("Ruta de conciliación de cierre divergente")
    release = json.loads(release_path.read_bytes())
    final = json.loads(recovery.read_bytes()) if recovery.exists() else post
    if (release["terminal_sha256"] != digest(native) or release["cgroup_state"] != "removed"
            or release["lease"]["operation_sha256"] != key
            or release["lease"]["lease_id"] != execution["lease_id"]
            or release["execution_id"] != process["execution_id"]
            or release["postflight_sha256"] != digest(final) or final["process"] != process
            or final["lease_operation_sha256"] != key or final["exclusive_lease_verified"] is not True
            or final["cuda_pids"] != [] or final["host_snapshot"]["foreign_cuda_processes"] != []
            or final["resource_release_verified"] is not True or final["worker_close_verified"] is not True):
        raise ValueError("StageLease no acredita el postflight final de la operación")
    linkage = {"postflight_sha256": digest(post), "final_postflight_sha256": digest(final)}
    if (post["resource_release_verified"] is True and post["worker_close_verified"] is True
            and native["release"]["verified"] is True and native["release"]["worker_released"] is True):
        return {"mode": "worker_closed", **linkage}
    # Antes de cargar el modelo el cierre ordinario de CUDA puede no existir.
    # Además del release de StageLease y del cgroup retirado se exige la prueba
    # de la negativa en el guard de entrada y ningún trabajo del modelo.
    packet = slot / "packets" / key
    failure = json.loads((packet / "execution/failure.json").read_bytes())
    pending = json.loads((packet / "pending.json").read_bytes())
    if (digest(pending["expected"]) != key or failure["request_sha256"] != pending["expected"]["input"]["request_sha256"]
            or native["status"] != "STOPPED_MEMORY" or post["stop_reason"] != "host_resource_guard"
            or failure["stage"] != "resource_guard" or failure["status"] != "failed"
            or failure["code"] != "MEMORY_PRESSURE_BLOCKED" or failure["retry_permitted"] is not False
            or any(type(failure[k]) is not int or failure[k] != 0 for k in ("model_loads", "generate_calls"))
            or (packet / "execution/private/native-output.json").exists()):
        raise ValueError("No se acredita el veto anterior a la carga")
    return {"mode": "blocked_before_load", **linkage, "failure_sha256": digest(failure)}


def reserve_question(context, payload, rejected):
    """Dominio cerrado de plantillas sobre hechos explícitos del testigo.

    Sin clasificador visual no se acredita discriminación. Se exige nivel B
    y coincidencia de registro, forma canónica, objetivo y referente.
    """
    from src.tfg_phase0 import dq_recovery_policy as policy
    ledger = context.ObservationLedger(payload["original"], payload["history"], rejected)
    images = [{"image_ref": f"I{item['rank']}", "sha256": item["sha256"]}
              for item in payload["panel"]["images"]]
    if (not images or len({i["image_ref"] for i in images}) != len(images)
            or any(not re.fullmatch("[a-f0-9]{64}", i["sha256"]) for i in images)):
        return None
    choices = ledger.choices(reserve=True)
    for target in context.eligible_targets(ledger, images):
        key = target.entity + "|" + target.attribute
        literal = choices.get(key)
        if (not literal or literal in rejected or target.attribute not in
                {"color", "forma", "plantas", "cantidad", "anchura"}
                or target.entity.split(":")[0] not in {
                    "banco", "edificio", "fachada", "fuente", "escultura", "cartel", "placa",
                    "estanque", "puerta", "ventana", "puente", "camino", "sendero", "calle", "paseo", "acera",
                    "barandilla", "farola", "reja", "árbol", "arbusto", "quiosco", "portal"}
                or (target.attribute == "color" and target.entity.split(":")[0] in context._AREA_SURFACES)
                or (target.attribute == "forma" and target.entity.split(":")[0] in {"edificio", "fachada"})
                or context.target_issue(ledger, target, literal)):
            continue
        parsed, issue = ledger.check(literal)
        if (issue or not parsed or parsed.qualifier or parsed.additional or
                ledger.premise_check(literal)[0] or ledger.entities[target.entity].status != {"observado"}):
            continue
        checks = {"nonredundant": (parsed.entity, parsed.property) not in ledger.asked,
                  "grounded_options_or_neutral": bool(target.evidence),
                  "same_visual_referent": parsed.entity == target.entity,
                  "human_answerable": parsed.property == target.attribute,
                  "discriminative": False}
        level, reasons = policy.admission_level(checks, physical_environment=True,
                                               single_question=policy.valid_rejected_question(literal))
        if level == "B" and not reasons:
            return dict(question=literal, referent=target.entity, property=target.attribute,
                        observation_check=ledger.evidence(parsed), checks=checks, level=level,
                        reviewer="observable-templates/v1", reasons=[], model_calls=0)
    return None


def current_prefix(session, payload, digest):
    index = session["round"]
    return (len(session["turns"]) == index and session["turns"] == payload["history"]
            and all(turn["answer"] is not None for turn in session["turns"])
            and session["description"] == payload["original"] and len(session["rankings"]) == index + 1
            and payload["ranking"] == session["rankings"][index]["ranking"]
            and session["panels"][index] == {"round":index, "ranking_sha256":digest(payload["ranking"]),
                                             **payload["panel"]})


def verified_question_prefix(store, session, payload, digest):
    """Verifica el texto admitido, sus turnos y el ranking vigente antes de respaldar a DQ."""
    from hashlib import sha256
    from src.tfg_phase0.dialogue_text_blocks import literal_turn

    n = session["round"]
    if (type(n) is not int or n not in (0, 1, 2) or not current_prefix(session, payload, digest)
            or len(session["queries"]) != n+1 or len(session["panels"]) != n+1
            or session["source"] != "supervised" or session["reserve_size"] != 50):
        return False
    state = session["text_state"]
    if (state["query_id"] != session["id"] or state["original"]["literal"] != session["description"]
            or state["original"]["sha256"] != sha256(session["description"].encode()).hexdigest()
            or len(state["events"]) != n+1 or state["variant"] != "en_cartographic"):
        return False
    active = []
    for i, event in enumerate(state["events"]):
        admitted = session["text_admissions"][str(i)]
        review, proposal = event["review"], event["proposal"]
        block, = proposal["output"]
        units = [u["text"] for u in block["units"]]
        source = session["description"] if not i else session["turns"][i-1]["answer"]
        if i:
            turn = session["turns"][i-1]
            if proposal["turns"] != [literal_turn(turn["question"], turn["answer"])]:
                return False
        elif proposal["turns"]:
            return False
        action = admitted["final_verdict"]["decision"]
        if (admitted["source"] != source or admitted["turn"] != i or block["turn"] != i
                or any(u.get("replaces") for u in block["units"]) or units != admitted["admitted_units"]
                or review["decision"] != "admitted" or review["verdict"] != admitted["final_verdict"]
                or review["proposal_sha256"] != digest(proposal)
                or action not in {"admit", "continue_with_warning", "keep_previous"}
                or (action == "keep_previous") != (not units) or (not i and not units)
                or sha256(admitted["raw_output"].encode()).hexdigest() != proposal["origin"]["native_output_sha256"]):
            return False
        active.extend(units)
        query = session["queries"][i]
        tokens = query["accumulated"]
        if (query["status"] != "READY_FOR_CT2L" or query["context_positions"] != 300
                or query["round"] != i or query["query_id"] != session["id"]
                or query["variant"] != "en_cartographic" or query["text"] != " ".join(active)
                or query["state_sha256"] != digest({**state, "events":state["events"][:i+1]})
                or query["text_sha256"] != sha256(query["text"].encode()).hexdigest()
                or not re.fullmatch("[a-f0-9]{64}", query["effective_token_ids_sha256"])
                or type(tokens["positions"]) is not int or not 2 < tokens["positions"] <= 300
                or tokens["special_tokens"] != 2 or tokens["positions"] != tokens["content_tokens"] + 2):
            return False
        rank = session["rankings"][i]
        native = rank["ranking"]["native_ranking"]
        if (rank["query"] != query or rank["round"] != i or native["ground_truth_used"] is not False
                or native["text_sha256"] != query["text_sha256"] or native["query"]["text"] != query["text"]
                or len(rank["reserve"]) != 50 or rank["reserve"] != rank["ranking"]["results"][:50]
                or len(set(native["reserve_top50"])) != 50
                or [c["candidate_id"] for c in rank["reserve"]] != native["reserve_top50"]):
            return False
        rows = native["ranking"]
        results = rank["ranking"]["results"]
        if (rank["ranking"]["exhaustive"] is not True or len(rows) != len(results)
                or len({row["candidate_id"] for row in rows}) != len(rows)
                or any(result != {"candidate_id": row["candidate_id"], "rank": j, "lat": row["latitude"],
                                  "lon": row["longitude"], "score": row["cosine_similarity"]}
                       for j, (row, result) in enumerate(zip(rows, results, strict=True), 1))):
            return False
        ranking_sha = digest({"rows": rows, "reserve": rows[:50], "top_k": rows[:10],
                              "text_sha256": native["text_sha256"]})
        for stage in ("text", "retrieval"):
            worker, = (r for r in session["workers"] if r["operation"]["stage"] == stage
                       and r["operation"]["round"] == i)
            terminal = worker["terminal"]
            if (worker["operation"]["session_id"] != session["id"] or worker["status"] != "SUCCEEDED"
                    or terminal["status"] != "SUCCEEDED" or terminal["released"] is not True
                    or any(terminal[k] != v for k,v in worker["operation"].items())):
                return False
            telemetry = terminal["telemetry"]
            physical = telemetry.get("supervisor_terminal")
            projection = telemetry.get("ct2l_projection")
            if bool(physical) == bool(projection):
                return False
            if physical and (physical["status"] != "SUCCEEDED" or physical["ground_truth_used"] is not False):
                return False
            if stage == "text":
                if (not physical or terminal["result"]["raw_output"] != admitted["raw_output"]
                        or physical["result"]["raw_output"] != admitted["raw_output"]
                        or physical["result"]["stage"] != f"E{i}"
                        or physical["result"]["variant"] != "en_cartographic"):
                    return False
            elif (terminal["result"] != rank["ranking"] or (physical or projection)["ranking_sha256"] != ranking_sha
                  or physical and physical["release_verified"] is not True):
                return False
            elif projection:
                if (projection["sha256"] != digest({k: v for k, v in projection.items() if k != "sha256"})
                        or projection["destination"]["operation"] != worker["operation"]
                        or projection["ground_truth_used"] is not False or projection["new_native_launches"] != 0
                        or projection["new_model_forwards"] != 0):
                    return False
    return (query["text"] == payload["accumulated_description"]
            and store.question_retrieval_hash(session) == payload["ct2l_terminal_sha256"])


class DevelopmentQuestionFallback:
    def view(self, session_id):
        view = super().view(session_id)
        state = self.load(session_id)
        for turn in view.get("turns", ()):
            index = turn["round"] - 1
            evidence = state.get("development_fallbacks", {}).get(str(index), {})
            if evidence.get("level") in {"A", "B"} and evidence["question"] == turn["question"]:
                turn["question_origin"] = "deterministic_fallback"
                continue
            for record in state["workers"]:
                if record["operation"]["stage"] == "question" and record["operation"]["round"] == index:
                    if origin := record.get("question_origin"):
                        turn["question_origin"] = origin
                    break
        return view

    def generate_question(self, session, event, payload):
        from backend.atlas_api.dialogue_workers import StageStopped
        from src.tfg_phase0 import dq_recovery_policy
        try:
            return super().generate_question(session, event, payload)
        except StageStopped as error:
            if error.code not in BLOCKED | {dq_recovery_policy.TECHNICAL_END, "NO_ELIGIBLE_QUESTION"}:
                raise
            try:
                selected = self._review_fallback(session, event, payload, trigger=error.code)
            except (OSError, ValueError, RuntimeError, TypeError, KeyError, IndexError) as problem:
                if event.is_set():
                    raise StageStopped("CANCELLED") from problem
                raise StageStopped("DEVELOPMENT_FALLBACK_FAILED", str(problem)) from problem
            if selected is None:
                raise
            return selected, []

    def _review_fallback(self, session, event, payload, *, trigger=None):
        from backend.atlas_api.dialogue_personal_question_review import make_receipt
        from research.dq_pilot53_supervisor import native_bytes, publish
        from research.dq_pilot_stage_lease_v1 import StageLease
        from scripts.personal_dq_cpu import _released_attempt, dq
        from scripts.personal_review_runtime import fingerprint, infer
        from scripts.personal_review_worker import IDENTITY
        from src.tfg_phase0 import dq_recovery_policy
        from src.tfg_phase0.dialogue_text_blocks import digest
        from src.tfg_phase0.dq_property_choices import property_choices

        case = self.root.parent.parent
        scope = json.loads((case / "scope.json").read_bytes())
        sid, index = session["id"], session["round"]
        eligibility = scope.get("development_question_fallback")
        if (eligibility != {"id": sid, "description": session["description"], "development_only": True}
                or scope["campaign_authorized"] or scope["ground_truth_used"] or session["question_maximum_attempts"] != 3):
            return None

        def eligible_prefix():
            if "development_selection" in scope:
                return verified_question_prefix(self, session, payload, digest)
            return current_prefix(session, payload, digest)

        attempts = session.get("question_recoveries", {}).get(str(index), [])
        blocked = trigger in BLOCKED
        if (blocked or "development_selection" in scope) and not eligible_prefix():
            return None
        if blocked and (scope.get("development_literal_reserve") != "observable-templates/v1"
                        or scope.get("development_semantic_targets") != "dq-preselected-target-v2"
                        or event.is_set()):
            return None
        unsafe = trigger == "GB10_UNSAFE"
        exhausted_catalogue = (trigger == "NO_ELIGIBLE_QUESTION" and scope.get("personal_dq_observation_ledger")
                               and session.get("question_catalogue_exhaustions", {}).get(str(index))
                               == {"attempt":3, "options":0, "native_launched":False})
        if not blocked and len(attempts) != (2 if exhausted_catalogue else 3):
            return None
        lease = StageLease.for_host()
        operations = case / "expanded/operations"
        root = case / "question-work" / sid
        dirs = [root / f"dq-q{index+1}-slot{slot}" for slot in range(1, len(attempts)+1)]
        proofs = [_released_attempt(session, index, attempt, folder, lease, operations)
                  for attempt, folder in zip(attempts, dirs, strict=True)]
        if lease.owner.exists() or any(p["device"] != dq.PROFILE for p in proofs):
            raise ValueError("El respaldo requiere GB10 liberado")
        veto = {}
        if blocked:
            if len(attempts) >= 3:
                raise ValueError("Sin ranura de pregunta")
            worker = session["workers"][-1]
            terminal = worker["terminal"]
            op = worker["operation"]
            veto = terminal.get("telemetry", {}).get("gb10_unsafe", {})
            if (op["stage"] != "question" or op["round"] != index or op["session_id"] != sid
                    or any(terminal.get(k) != v for k,v in op.items())
                    or worker["status"] != trigger or terminal["status"] != trigger
                    or terminal["released"] is not True or terminal.get("result") not in (None, {})
                    or worker.get("question_review") or worker.get("question_admission")):
                raise ValueError("El veto GB10 no coincide con la ronda")
            if not unsafe:
                from scripts.personal_dq_cpu import _generator_release
                slot = root / f"dq-q{index+1}-slot{len(attempts)+1}"
                proof = _generator_release(session, index, worker, slot, lease, (trigger,))
                if proof["device"] != dq.PROFILE or (slot / "review-request.json").exists():
                    raise ValueError("El terminal no es un veto liberado de GB10")
                proof["reconciliation"] = reconcile_after_veto(slot, worker, lease, digest)
                proofs.append(proof)
            elif veto.get("released_attempts") == proofs and any(p["status"] == "STOPPED_MEMORY" for p in proofs):
                pass
            elif (key := veto.get("unclaimed")) and re.fullmatch(r"[a-f0-9]{64}", key):
                packet = root / f"dq-q{index+1}-slot{len(attempts)+1}" / "packets" / key
                from scripts.personal_dq_cpu import POLICY
                pending = json.loads((packet / "pending.json").read_bytes())
                expected, plan = pending["expected"], pending["plan"]
                if (digest(expected) != key or plan["operation_sha256"] != key
                        or plan["execution_variant"] != dq.PROFILE or plan["maximum_launches"] != 1
                        or plan["retries"] != 0 or expected["component"] != "dq_pilot"
                        or expected["ground_truth_used"] is not False
                        or expected["input"]["request"]["question_recovery"]["version"] != POLICY
                        or expected["operation_id"] != op["operation_id"]
                        or expected["stage"] != f"E{index}" or expected["input"]["pgx_session_id"] != sid
                        or expected["input"]["ct2l_terminal_sha256"] != payload["ct2l_terminal_sha256"]
                        or any((lease.root / f"{key}.{kind}.json").exists()
                               for kind in ("claim", "execution", "release"))):
                    raise ValueError("El preflight de GB10 tiene un claim o no coincide con la ronda")
            else:
                raise ValueError("Falta evidencia del veto GB10")
        previous = session.get("question_recoveries", {})
        local = scope.get("personal_dq_structured_intent") or scope.get("personal_dq_contextual_retries")
        cumulative = scope.get("development_semantic_targets") == "dq-preselected-target-v2"
        items_in_scope = (previous.get(str(k), ()) for k in range(index + 1)) if cumulative or not local else (
            previous.get(str(index), ()),)
        rejections = [literal for items in items_in_scope for item in items
                      if not (cumulative and item["attempt"]["operation"]["round"] < index
                              and item["attempt"].get("semantic_target", {}).get("issue") == "unsupported_modifier")
                      and (literal := item["attempt"].get("question_review", {}).get("rejected_literal"))]
        record = {"origin":"deterministic_fallback", "round":index+1, "released_attempts":proofs,
                  "trigger":trigger or dq_recovery_policy.TECHNICAL_END, "gb10_veto":veto}
        record["cause"] = ("memory" if trigger in {"STOPPED_MEMORY", "GB10_UNSAFE"} else
                           "technical" if blocked or any(a["category"] != "semantic" for a in attempts)
                           else "semantic")
        if blocked:
            from src.tfg_phase0 import dq_iterative_context as context
            choice = reserve_question(context, payload, rejections)
            if choice is None:
                return None
            # No hay resultado generativo autorizado en este terminal. Los
            # SUCCEEDED se reanudan por execute/review_question sin regenerar.
            with self.lock:
                self.sync_cancellation(session)
                if (lease.owner.exists() or event.is_set() or not eligible_prefix()
                        or datetime.now(timezone.utc) >= datetime.fromisoformat(scope["last_new_stage"])):
                    return None
                evidence = {**record, **choice, "operation_id":op["operation_id"],
                            "input_sha256":digest(payload), "ground_truth_used":False}
                work = root / f"respaldo-q{index+1}"
                # Tras una interrupción puede existir el recibo sin el turno.
                # Recalcular desde el veto conciliado y exigir igualdad de bytes.
                prior = session.get("development_fallbacks", {}).get(str(index))
                data = native_bytes(evidence)
                decision = work / "decision.json"
                if (work.is_symlink() or decision.is_symlink()
                        or decision.exists() and decision.stat().st_nlink != 1
                        or prior is not None and (native_bytes(prior) != data or not decision.is_file())
                        or decision.exists() and (not decision.is_file() or decision.read_bytes() != data)):
                    raise ValueError("Recibo del respaldo divergente")
                work.mkdir(mode=0o700, exist_ok=True)
                publish(decision, data)
                session.setdefault("development_fallbacks", {})[str(index)] = evidence
                return choice["question"]
        if scope.get("personal_dq_observation_ledger"):
            from src.tfg_phase0.dq_iterative_context import ObservationLedger
            ledger = ObservationLedger(payload["original"], payload["history"], rejections)
            if exhausted_catalogue and (ledger.choices() or (root / f"dq-q{index+1}-slot3").exists()):
                raise ValueError("El repertorio del tercer intento no está agotado o el despacho existe")
            if exhausted_catalogue:
                record["catalogue_exhaustion"] = session["question_catalogue_exhaustions"][str(index)]
            choices = ledger.choices(reserve=True)
        else:
            ledger = None
            choices = property_choices(payload["original"], payload["history"], rejections)
        work = root / f"respaldo-q{index+1}"
        work.mkdir(mode=0o700, exist_ok=True)
        if not choices:
            publish(work / "decision.json", native_bytes({**record, "status": "NO_ELIGIBLE_PROPERTY"}))
            return None

        def live():
            if event.is_set() or datetime.now(timezone.utc) >= datetime.fromisoformat(scope["last_new_stage"]):
                raise ValueError("El respaldo ya no está vigente")

        live()
        candidate, literal = next(iter(choices.items()))
        referent, prop = candidate.split("|" if ledger else ":")
        if ledger:
            question, issue = ledger.check(literal)
            if not issue and local:
                _, issue = ledger.generative_check(literal, bounded_open=True, premise_control=True)
            if issue:
                raise ValueError("El respaldo no corresponde a una propiedad pendiente")
            record["observation_check"] = ledger.evidence(question)
        projection = {"main_question":literal, "clarifications":[]}
        review = {**record, "question":literal, "property":prop, "referent":referent, "projection":projection,
                  "round_sha256":digest(projection), "reviewer":IDENTITY, "ground_truth_used":False,
                  "admission_policy":session["question_policy"], "previous_turns":payload["history"],
                  "description_initial":payload["original"], "images":[]}
        inputs = work / "input"
        inputs.mkdir(mode=0o700, exist_ok=True)
        publish(work / "solicitud.json", native_bytes(review))
        publish(inputs / "dialogue.json", native_bytes({"description":payload["original"], "turns":payload["history"],
                                                        "question":literal, "image_refs":[]}))
        # El respaldo y su revisión solo observan el testimonio sellado.
        from io import BytesIO
        from PIL import Image
        sheet = BytesIO()
        Image.new("RGB", (280, 265), "#f4f3ef").save(sheet, "JPEG")
        publish(inputs / "panel.jpg", sheet.getvalue())
        worker = case / "personal_review_worker.py"
        if fingerprint(worker) != scope["personal_question_reviewer"]["worker_sha256"]:
            raise ValueError("Revisor de respaldo divergente.")
        started = monotonic()
        verdict, proof = infer(work, session=sid, scope_hash=digest(review), worker=worker,
                               deadline=scope["last_new_stage"], live=live)
        receipt = make_receipt(review, verdict, proof, monotonic()-started)
        level, reasons = dq_recovery_policy.admission_level(
            receipt["checks"], physical_environment=receipt["interrogatives"][0]["physical_environment"],
            single_question=dq_recovery_policy.valid_rejected_question(literal))
        if not receipt["interrogatives"][0]["natural_spanish"]:
            level, reasons = "C", [*reasons, "natural_spanish"]
        live()
        evidence = {**review, "level":level, "reasons":reasons, "receipt":receipt}
        publish(work / "decision.json", native_bytes(evidence))
        session.setdefault("development_fallbacks", {})[str(index)] = evidence
        return literal if level in {"A","B"} else None
