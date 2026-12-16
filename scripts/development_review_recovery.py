"""Revalida una decisión proyectada antes de gastar el siguiente intento GB10."""
from pathlib import Path


def recovery_source(source, replace):
    """Extiende solo la copia de desarrollo, conservando el cotejo físico previo."""
    prefix = '''    review_key = reviewer["operation_sha256"]'''
    skip = '''    terminal = dq.read(review_root / "revision-local/state" / review_key / "decision.json")["terminal"]'''
    checks = '''    if "projection" in reviewer:
        from backend.atlas_api.dialogue_personal_question_review import make_receipt
        from backend.atlas_api.dialogue_sessions import flexible_review_verdict
        from scripts.development_review_cache import project_review
        case = operations.parent.parent
        operation = record["operation"]
        scope = dq.read(review_root / "question-review.request.json")
        current_receipt = dq.read(review_file)
        target = record["terminal"]
        question = target["result"]
        dq.require(operation["stage"] == "question" and target["status"] == "SUCCEEDED"
                   and target["released"] is True and scope["operation_id"] == operation["operation_id"]
                   and scope["projection"]["main_question"] == question["main_question"]
                   and scope["projection"]["clarifications"] == question["clarifications"]
                   and current_receipt["round_sha256"] == scope["round_sha256"]
                   and not lease.owner.exists(), "Otra pregunta para la revisión proyectada")
        match = project_review(case, operation["session_id"], scope, review_root / "revision-local", make_receipt)
        dq.require(match is not None and current_receipt == make_receipt(
                   scope, *match, current_receipt["wall_seconds"]), "Proyección anterior divergente")
        level, reasons = flexible_review_verdict(scope, current_receipt)
        dq.require(status in {"ACCEPTED", "REJECTED"} and (level == "C") == (status == "REJECTED")
                   and record["question_admission"] == {"level": level, "reasons": reasons},
                   "Decisión proyectada incompatible con el estado del intento")
        index = dq.read(case / "review-cache.json")
        entry = index["entries"][reviewer["match_sha256"]]
        dq.require(dq.digest(entry) == reviewer["entry_sha256"], "Ha cambiado la fuente proyectada")
        terminal = entry["decision"]["terminal"]
        review_key = reviewer["source_review_operation"]
        expected_release = reviewer["source_release_sha256"]
    else:
        review_key = reviewer["operation_sha256"]
        expected_release = reviewer["release_sha256"]
        terminal = dq.read(review_root / "revision-local/state" / review_key / "decision.json")["terminal"]'''
    candidate = replace(source, skip+'\n', '')
    candidate = replace(candidate, prefix, checks)
    candidate = replace(candidate,'and binding(review_release)["sha256"] == reviewer["release_sha256"]',
                        'and binding(review_release)["sha256"] == expected_release')
    compile(candidate, "personal_dq_cpu.py", "exec")
    return candidate.encode()


def bind_release_checker(scope, write, replace):
    from scripts.development_review_cache import fingerprint
    sources = scope["historical_sources"]
    key = "scripts.personal_dq_cpu"
    previous = sources[key]
    path = Path(previous["path"])
    if fingerprint(path) != previous["sha256"]:
        raise ValueError("El verificador histórico de recuperación ha cambiado")
    sources[key] = write("personal_dq_cpu.py",recovery_source(path.read_text(), replace))
