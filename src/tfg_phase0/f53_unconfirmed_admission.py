"""Control de admisión F5.3 para relaciones bajo falta de confirmación."""

from .f53_closure_evidence import polarity_scopes
from .f5_geographic_extraction import issue


def unconfirmed_observation_issues(text, extraction):
    issues = []
    scopes = [scope for scope in polarity_scopes(text) if scope.kind == "unconfirmed"]
    if not scopes:
        return issues
    observations = [*extraction["entities"], *extraction["relations"],
                    *(attribute for entity in extraction["entities"] for attribute in entity["attributes"])]
    for observation in observations:
        evidence = observation["evidence"]
        span = evidence["span"]
        if (observation["negated"] or evidence["support"] == "explicit") and any(
            span["start"] < scope.end and scope.marker_end < span["end"] for scope in scopes
        ):
            bounds = f"text[{span['start']}:{span['end']}]"
            issues.append(issue("f53_uncertainty_asserted", "error", f"Observación explícita bajo incertidumbre en {bounds}."))
            if observation["negated"]:
                issues.append(issue("f53_negation_without_literal_denial", "error", f"Negación sin respaldo en {bounds}."))
    return issues
