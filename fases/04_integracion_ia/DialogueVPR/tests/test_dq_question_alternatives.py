import pytest

from src.tfg_phase0.dq_question_alternatives import project_alternatives, select_alternative


class RejectedQuestion(ValueError):
    def __init__(self, reasons):
        self.reasons = reasons


def test_independent_alternatives_preserve_literals_and_reject_only_invalid_option():
    def project(raw, **kwargs):
        assert kwargs["maximum"] == 1
        question = raw.partition("<question>")[2].removesuffix("</question>")
        if "imagen" in question:
            raise RejectedQuestion(["question:internal_or_ambiguous_reference"])
        return {"main_question": question, "clarifications": []}

    first = "¿Hay árboles junto a la acera?"
    second = "¿Qué material predomina en el pavimento?"
    raw = f"<think>Contraste de vistas</think><question>{first}\n¿Ves la imagen?\n{second}</question>"
    admitted, rejected = project_alternatives(raw, request={"question_alternatives": 3},
                                            request_sha256="hash", project=project,
                                            error_type=RejectedQuestion, maximum=1)
    assert [row["literal"] for row in admitted] == [first, second]
    assert [row["index"] for row in admitted] == [0, 2]
    assert rejected == [{"index": 1, "literal": "¿Ves la imagen?",
                         "reasons": ["question:internal_or_ambiguous_reference"]}]


def test_prefers_verified_contrast_and_keeps_minor_style():
    candidates = [{"index": index, "literal": literal} for index, literal in enumerate((
        "¿Hay una fuente?", "¿El pavimento es de adoquines?", "¿Hay escalones?",
    ))]
    base = {"methodological": True, "answerable": True, "grounded": True, "novel": True,
            "minor_style": False, "first_visible_state": ["I1"], "second_visible_state": ["I2"]}
    reviews = [{**candidate, **base} for candidate in candidates]
    reviews[0].update(grounded=False, first_visible_state=["I1", "I3"])
    reviews[1].update(minor_style=True, first_visible_state=["I1", "I3"])
    selected, reported = select_alternative(candidates, reviews, panel_refs={"I1", "I2", "I3"})
    assert selected == reported[1]
    assert [row["category"] for row in reported] == ["unsupported_premise", "useful_minor_style", "useful"]
    reviews[1]["first_visible_state"] = ["I4"]
    with pytest.raises(ValueError, match="ajeno al panel"):
        select_alternative(candidates, reviews, panel_refs={"I1", "I2", "I3"})
