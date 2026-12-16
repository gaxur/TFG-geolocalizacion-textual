"""Presentación de las advertencias de cobertura de la consulta personal."""
from .dialogue_personal_view import personal_view as base_view


def personal_view(session, *, authorized_session):
    view = base_view(session, authorized_session=authorized_session)
    for row in view.get("interpretations", ()):
        receipt = session["text_admissions"][str(row["round"])]
        verdict = receipt.get("final_verdict", {})
        if (isinstance(receipt.get("admitted_units"), list)
                and verdict.get("decision") == "continue_with_warning"
                and verdict.get("warning") == "SEMANTIC_COVERAGE_UNVERIFIED"):
            row.update(verified=False, coverage_warning=True, reason=verdict["warning"])
    return view
