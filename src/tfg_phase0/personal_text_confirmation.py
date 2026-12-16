"""Revisión personal de una salida nativa en una rama supervisada de desarrollo.

La autorización se suministra desde el controlador. El expediente automático
y los literales del observador se consideran de solo lectura.
"""
import re
from uuid import UUID

from . import dialogue_text_blocks as blocks
from . import qwen_cartographic_normalization as normalization
from . import qwen_grounded_clauses as grounded

POLICY = "personal-observer-text-confirmation-v1"
BASIS = "personal_observer_confirmation"
QWEN = "Qwen/Qwen3-8B"
COVERAGE = {"UNVERIFIED", "HISTORY_UNVERIFIED"}
_INVALID = (ValueError, KeyError, TypeError, AttributeError, IndexError)


def require(condition):
    if not condition:
        raise blocks.BlockError("La oferta personal no corresponde a esta fuente, etapa o decisión.")


def _identity(session, scope):
    require(set(scope) == {"session_id", "source_session_id", "original_sha256"})
    for key in ("session_id", "source_session_id"):
        require(str(UUID(scope[key])) == scope[key])
    sid, source = scope["session_id"], scope["source_session_id"]
    require(sid != source and session["id"] == source and session["source"] == "supervised"
            and session["mode"] == "normal" and session.get("cartographic_fidelity") == normalization.ADMISSION)
    state = session["text_state"]
    require(state["query_id"] == source and state["variant"] == blocks.CARTOGRAPHIC
            and state["original"]["literal"] == session["description"]
            and state["original"]["sha256"] == blocks.text_digest(session["description"]) == scope["original_sha256"])
    if "personal_branch" in session:
        branch = session["personal_branch"]
        require(branch["id"] == sid and branch["parent_id"] == source)


def _pieces(texts):
    return [literal for text in texts for _, _, literal in grounded.fragments(text)]


def _known_structure(text, lang):
    parsed = grounded.parse(text, lang)
    return [[part.kind, *part.value] for part in parsed] if parsed is not None else None


def _constituents(text, lang):
    # Solo se cotejan constituyentes completos y emparejados. Las comas y las
    # conjunciones dentro de inscripciones pertenecen a la cita literal.
    delimiters = r",|\b(?:y|e)\b" if lang == "es" else r",|\band\b"
    pattern = re.compile(delimiters, re.I)
    quoted = [m.span() for m in grounded._QUOTED.finditer(text)]
    start, pieces = 0, []
    for split in pattern.finditer(text):
        if any(a <= split.start() < b for a,b in quoted):
            continue
        if part := text[start:split.start()].strip():
            pieces.append(part)
        start = split.end()
    if part := text[start:].strip():
        pieces.append(part)
    return pieces


def _check_known_constituents(es, en):
    left,right = _constituents(es,"es"),_constituents(en,"en")
    if len(left) != len(right) or len(left) <= 1:
        return
    for a,b in zip(left,right,strict=True):
        ca,cb = _known_structure(a,"es"),_known_structure(b,"en")
        if ca is not None and cb is not None:
            require(ca == cb)
            continue
        # Un sintagma coordinado puede carecer del verbo que le precede.
        la,lb = grounded._lex(a,"es"),grounded._lex(b,"en")
        if la and lb:
            na,nb = grounded._nominals(la,"es"),grounded._nominals(lb,"en")
            if na and nb and len(na) == len(nb) == 1 and na[0].kind == nb[0].kind == "entity":
                require(na == nb)


def _check_clauses(source, units, prior, active):
    spanish, english = _pieces([source]), _pieces(units)
    require(spanish and len(spanish) == len(english))
    known = grounded.lexicon
    for es,en in zip(spanish,english,strict=True):
        local = normalization._verdict(es,[en],[],{},source_bound=True)
        require(local["decision"] == "admit" or
                (local["category"] == "lack_of_coverage" and local["reason"] in COVERAGE))
        left, right = _known_structure(es,"es"),_known_structure(en,"en")
        require(left is None or right is None or left == right)
        _check_known_constituents(es,en)
        # Citas perceptuales son literales, incluidos orden, mayúsculas y negación.
        quotes = lambda text: [next(x for x in m.groups() if x is not None)
                               for m in grounded._QUOTED.finditer(text)]
        require(quotes(es) == quotes(en))
    for language, pieces, previous in (("es",spanish,_pieces(prior)),("en",english,_pieces(active))):
        marker = known.v4.baseline.MARKER[language]
        require(not any(marker.match(part) for part in pieces))
        cleaned = [part.casefold().strip().rstrip(".;") for part in pieces]
        prev = {part.casefold().strip().rstrip(".;") for part in previous}
        require(len(set(cleaned)) == len(cleaned) and not prev.intersection(cleaned))
        rows = [{"structure":structure} for text in [*previous,*pieces]
                if (structure:=_known_structure(text,language)) is not None]
        require(not grounded._conflicting_statements(rows))
        original,_ = known._parse(previous,language)
        observed,_ = known._parse(pieces,language)
        require(not any(known.v4._conflict(fact,old) for fact in observed for old in (*original,*observed)))


def _verified_material(session, scope, index):
    _identity(session,scope)
    require(type(index) is int and 0 <= index <= 3)
    state = {**session["text_state"],"events":session["text_state"]["events"][:index]}
    history,active = blocks._replay(state)
    require(len(state["events"]) == index)
    literal_turns = [blocks.literal_turn(" ".join([turn["question"],*turn["clarifications"]]), turn["answer"])
                     for turn in session["turns"][:index]]
    require(len(literal_turns) == index and history == literal_turns[:max(0,index-1)])
    turns = literal_turns[-1:] if index else []
    arm = "flexible" if index else "common"
    version = session.get("qwen_units_prompt_version",blocks.CARTOGRAPHIC_UNITS_PROMPT_VERSION)
    request = blocks.cartographic_request(state,turns,arm=arm,
                units_only=bool(index and session.get("flexible_units_only")),units_prompt_version=version)
    payload = {"state":state,"turns":turns,"request":request}
    records = [r for r in session["workers"] if r["operation"]["stage"] == "text" and r["operation"]["round"] == index]
    require(len(records)==1)
    record, = records
    op, terminal = record["operation"],record["terminal"]
    require(op["session_id"] == scope["source_session_id"] and op["source"] == "supervised"
            and str(UUID(op["operation_id"])) == op["operation_id"] and op["input_sha256"] == blocks.digest(payload)
            and all(terminal[key] == value for key,value in op.items())
            and record["status"] == terminal["status"] == "SUCCEEDED" and terminal["released"] is True)
    telemetry = terminal["telemetry"]
    release,supervised = telemetry["dispatch_release"],telemetry["supervisor_terminal"]
    require(release["status"] == "SUCCEEDED" and all(blocks._sha(release[k])
            for k in ("terminal_sha256","release_sha256"))
            and release["terminal_sha256"] == blocks.digest(supervised)
            and supervised["operation_id"] == op["operation_id"] and supervised["component"] == "qwen"
            and supervised["stage"] == f"E{index}" and supervised["status"] == "SUCCEEDED"
            and supervised["ground_truth_used"] is False
            and all(supervised["release"][k] is True for k in ("verified","policy_compliant","worker_released","cuda_released")))
    output = terminal["result"]
    raw = output["raw_output"]
    native = supervised["result"]
    require(output["producer"] == QWEN == native["model"]["model_id"]
            and raw == native["raw_output"] and output["format_proof"] == native["format_proof"])
    admission = normalization.assess_verified(payload,raw,output["format_proof"])
    require(admission == session["text_admissions"][str(index)]
            and admission["structural"]["decision"] == "accept" and admission["admitted_units"] is None
            and not admission["changes_applied"] and not admission["changes_proposed"]
            and admission["corrected_output"] is None and admission["proposed_output"] is None)
    for verdict in (admission["original_verdict"],admission["final_verdict"]):
        require(verdict["decision"] == "terminal" and verdict["category"] == "lack_of_coverage"
                and verdict["reason"] in COVERAGE)
    proposal = blocks.cartographic_proposal(state,turns,request,raw_output=raw,producer=QWEN)
    units = [u["text"] for u in proposal["output"][0]["units"]]
    require(units and not any(u["replaces"] for u in proposal["output"][0]["units"]))
    original = state["original"]["literal"]
    source = turns[0]["answer"] if index else original
    require(source == admission["source"])
    _check_clauses(source,units,[original,*[t["answer"] for t in history]] if index else [],active.values())
    offer = {"policy":POLICY,**scope,"round":index,"original_es":original,"source_es":source,
             "question_es":turns[0]["question"] if index else None,
             "raw_output":raw,"units_en":units,"source_sha256":blocks.text_digest(source),
             "raw_output_sha256":blocks.text_digest(raw),"units_sha256":blocks.digest(units),
             "state_sha256":blocks.digest(state),"proposal_sha256":blocks.digest(proposal),
             "automatic_admission_sha256":blocks.digest(admission),"automatic_reason":admission["final_verdict"]["reason"],
             "operation_id":op["operation_id"],"operation_sha256":blocks.digest(op),"terminal_sha256":blocks.digest(terminal),
             "native_terminal_sha256":release["terminal_sha256"],"release_sha256":release["release_sha256"],
             "prompt_sha256":request["prompt_sha256"],"format_proof_sha256":blocks.digest(output["format_proof"]),
             "producer":QWEN,"prompt_version":request["prompt_version"]}
    return {**offer,"offer_sha256":blocks.digest(offer)},state,proposal,arm


def _pending(session,scope):
    index = session["round"]
    require(session["status"] == "stopped" and session["stop_code"] == "TEXT_UNVERIFIED"
            and all(len(session[key]) == index for key in ("turns","queries","rankings","text_proposals"))
            and len(session["text_state"]["events"]) == index and session["workers"][-1]["operation"]["stage"] == "text"
            and session["workers"][-1]["operation"]["round"] == index
            and set(session["text_admissions"]) == {str(i) for i in range(index+1)})
    for n,event in enumerate(session["text_state"]["events"]):
        require(session["text_proposals"][n] == {key:event[key] for key in ("proposal","review")})
        if event["review"].get("decision") == "accepted":
            require(verified_personal_admission(session,n,scope=scope) is not None)
    return _verified_material(session,scope,index)


def personal_review_offer(session, *, scope):
    """Oferta actual. Una etapa computacional, un conflicto o un hash divergente la impiden."""
    try:
        return _pending(session,scope)[0]
    except _INVALID:
        return None


def _decision(offer,proposal,approval):
    require(set(approval) == {"offer_sha256","confirmed"} and approval["confirmed"] is True
            and approval["offer_sha256"] == offer["offer_sha256"])
    receipt = {"decision_basis":BASIS,"human_semantic_review":True,"offer":offer,"approval":dict(approval)}
    review = {"decision":"accepted","update_kind":"append","replacements":{},"proposal_sha256":blocks.digest(proposal),
              "reviewer":"personal_observer","evidence":blocks.digest(receipt),"decision_basis":BASIS,
              "checks":dict.fromkeys((*blocks.REVIEW_CHECKS,"cartographic_fidelity"),True)}
    return receipt,review


def confirm_personal_text(session, approval, *, scope):
    """Devuelve el nuevo estado textual, sin modificar el original ni efectuar inferencias."""
    try:
        offer,state,proposal,arm = _pending(session,scope)
        receipt,review = _decision(offer,proposal,approval)
        accepted = blocks.accept(state,proposal,review,arm=arm)
        return {"proposal":proposal,"review":review,"state":accepted,"receipt":receipt}
    except _INVALID as exc:
        raise blocks.BlockError("Confirmación personal obsoleta, incompleta o no admisible.") from exc


def verified_personal_admission(session, index, *, scope):
    """Coteja un evento confirmado con su terminal, rechazo automático y consentimiento."""
    try:
        require("personal_branch" in session and type(index) is int and 0 <= index <= 3)
        records = session["personal_confirmations"]
        events = session["text_state"]["events"]
        require(index < len(events) and events[index]["review"].get("decision_basis") == BASIS)
        confirmed = None
        for n,event in enumerate(events[:index+1]):
            matches = [r for r in records if r["offer"]["round"] == n]
            if event["review"].get("decision") != "accepted":
                require(not matches)
                continue
            require(len(matches) == 1)
            stored, = matches
            offer,_,proposal,arm = _verified_material(session,scope,n)
            receipt,review = _decision(offer,proposal,stored["approval"])
            require(receipt == stored and session["text_proposals"][n] == {"proposal":proposal,"review":review}
                    and event == {"proposal":proposal,"review":review,"arm":arm})
            confirmed = {"decision_basis":BASIS,"human_semantic_review":True,"round":n,
                         "raw_output":offer["raw_output"],"admitted_units":offer["units_en"],
                         "receipt_sha256":blocks.digest(receipt)}
        return confirmed
    except _INVALID:
        return None
